from __future__ import annotations

from typing import Any
import networkx as nx

from backend.data_ingestion import load_sensor_data
from backend.knowledge_graph import build_knowledge_graph
from backend.ontology_loader import LoadedOntology, load_ontology


_SCORING_METHODOLOGY = (
    "Deterministic heuristic evidence score (0-100), NOT a statistically calibrated probability: "
    "+35 for matching ontology diagnostic code (indicatesFault), "
    "+25 for matching observed sensor symptom signature, "
    "+15 for ontology-linked supporting Sensor_Reading (supportedBy), "
    "+10 for ontology-linked Failure_Mode (hasFailureMode), "
    "-15 if key sensor reading for the hypothesis is missing."
)

_INSPECTION_GUIDANCE = {
    "Master_Cylinder": "Perform hydraulic pressure hold test and inspect master cylinder internal seals.",
    "Brake_Line": "Inspect brake lines, hoses, and fittings for leaks, corrosion, or blockages.",
    "Brake_Fluid": "Check brake fluid reservoir level, moisture content, and signs of contamination.",
    "Brake_Pressure_Sensor": "Verify brake pressure sensor electrical connector, supply voltage, and zero-offset.",
    "ABS_Hydraulic_Modulator": "Run static ABS modulator valve actuation & isolation check using approved bench/scan tools.",
    "Brake_Pedal_Sensor": "Verify dual-channel pedal position sensor output and brake light switch plausibility.",
    "Brake_Pedal": "Inspect mechanical pedal linkage, return spring, and free-play travel.",
    "Brake_Booster": "Check vacuum/booster assist operation and check-valve integrity.",
    "Brake_Caliper": "Inspect front brake caliper piston movement, slide pins, and fluid seal.",
    "Rear_Brake_Caliper": "Inspect rear brake caliper piston movement and parking brake mechanism.",
    "Brake_Pad": "Measure friction pad thickness and check for uneven wear or glazing.",
    "Brake_Disc": "Inspect rotor disc thickness, runout, and thermal scoring.",
    "Front_Left_Wheel_Speed_Sensor": "Inspect front-left wheel speed sensor air gap, tone ring, and harness.",
    "Front_Right_Wheel_Speed_Sensor": "Inspect front-right wheel speed sensor air gap, tone ring, and harness.",
    "Rear_Left_Wheel_Speed_Sensor": "Inspect rear-left wheel speed sensor air gap, tone ring, and harness.",
    "Rear_Right_Wheel_Speed_Sensor": "Inspect rear-right wheel speed sensor air gap, tone ring, and harness.",
    "ABS_ECU": "Check ECU power, ground, and CAN bus communication integrity.",
}


def _edges_for(onto: LoadedOntology, source: str, rel: str) -> list[str]:
    return [r["target"] for r in onto.object_relationships if r["source"] == source and r["relationship"] == rel]


def get_missing_evidence(sensor: dict[str, Any]) -> list[str]:
    missing: list[str] = []
    if sensor.get("pedal_position") is None:
        missing.append("Brake pedal position reading is missing.")
    if sensor.get("brake_pressure") is None:
        missing.append("Hydraulic brake pressure reading is missing.")
    if sensor.get("vehicle_speed") is None:
        missing.append("Vehicle speed reading is missing.")

    ws = sensor.get("wheel_speeds") or {}
    for corner, val in ws.items():
        if val is None:
            missing.append(f"Wheel speed reading for '{corner}' is missing.")

    # Always note physical evidence that cannot be observed from telemetry alone
    missing.append("Physical brake fluid reservoir level & visual line-leak inspection not yet performed.")
    missing.append("Mechanical caliper, pad thickness, and master cylinder seal bench test not yet performed.")
    return missing


def get_supporting_evidence(sensor: dict[str, Any]) -> dict[str, Any]:
    ws = sensor.get("wheel_speeds") or {}
    observed_wheels = {k: v for k, v in ws.items() if v is not None}
    return {
        "vehicle_speed_kmh": sensor.get("vehicle_speed"),
        "pedal_position_pct": sensor.get("pedal_position"),
        "actual_brake_pressure_bar": sensor.get("brake_pressure"),
        "expected_brake_pressure_bar": sensor.get("expected_brake_pressure"),
        "wheel_speeds_kmh": observed_wheels,
        "sensor_status": sensor.get("sensor_status"),
        "diagnostic_codes": sensor.get("diagnostic_codes", []),
        "is_synthetic": True,
    }


def match_failure_signatures(sensor: dict[str, Any]) -> dict[str, bool]:
    pedal = sensor.get("pedal_position")
    pressure = sensor.get("brake_pressure")
    expected = sensor.get("expected_brake_pressure") or 30.0
    speed = sensor.get("vehicle_speed")
    status = str(sensor.get("sensor_status") or "").upper()
    codes = set(sensor.get("diagnostic_codes") or [])
    ws = sensor.get("wheel_speeds") or {}
    ws_vals = [v for v in ws.values() if v is not None]
    ws_missing = any(v is None for v in ws.values())
    ws_spread = (max(ws_vals) - min(ws_vals)) if len(ws_vals) >= 2 else 0.0

    low_pressure_under_braking = (
        pedal is not None and pedal >= 50.0 and pressure is not None and pressure < (expected * 0.5)
    )
    return {
        "low_pressure_under_braking": low_pressure_under_braking,
        "vehicle_in_motion_during_braking": speed is not None and speed > 5.0 and low_pressure_under_braking,
        "pedal_sensor_anomaly": pedal is None or "SIM_BRAKE_PEDAL_SENSOR" in codes or status == "FAULT",
        "wheel_speed_anomaly": ws_missing or ws_spread > 10.0 or "SIM_WHEEL_SPEED_SENSOR" in codes,
        "ecu_comm_anomaly": "SIM_ECU_COMMUNICATION" in codes or status == "COMM_LOST",
        "low_pressure_code_active": "SIM_LOW_BRAKE_PRESSURE" in codes or "SIM_BRAKE_FLUID_LOW" in codes,
        "abs_modulator_code_active": "SIM_ABS_MODULATOR" in codes,
    }


def identify_possible_faults(
    sensor: dict[str, Any],
    onto: LoadedOntology | None = None,
    graph: nx.DiGraph | None = None,
) -> list[dict[str, Any]]:
    data = onto or load_ontology()
    g = graph or build_knowledge_graph(data)
    signatures = match_failure_signatures(sensor)
    codes = set(sensor.get("diagnostic_codes") or [])

    # Check if there is truly insufficient evidence
    has_any_primary_reading = (
        sensor.get("pedal_position") is not None or sensor.get("brake_pressure") is not None
    )
    if not has_any_primary_reading and not codes:
        return []

    hypotheses_inds = [i for i in data.individuals if "Fault_Hypothesis" in i["types"]]
    candidates: list[dict[str, Any]] = []

    for hyp in hypotheses_inds:
        h_name = hyp["name"]
        linked_readings = _edges_for(data, h_name, "supportedBy")
        inspect_targets = _edges_for(data, h_name, "requiresInspection")
        matching_codes = [
            c for c in codes if h_name in _edges_for(data, c, "indicatesFault")
        ]

        # Collect ontology-linked failure modes on the suspected components
        failure_modes: list[str] = []
        rel_paths: list[str] = []
        for comp in inspect_targets:
            for fm in _edges_for(data, comp, "hasFailureMode"):
                if fm not in failure_modes:
                    failure_modes.append(fm)
                rel_paths.append(f"{comp} --hasFailureMode--> {fm}")
            rel_paths.append(f"{h_name} --requiresInspection--> {comp}")
        for mc in matching_codes:
            rel_paths.append(f"{mc} --indicatesFault--> {h_name}")
        for r in linked_readings:
            rel_paths.append(f"{h_name} --supportedBy--> {r}")

        # Symptom matching per hypothesis
        symptom_matched = False
        reason_parts: list[str] = []

        if h_name in (
            "Hypothesis_Hydraulic_Pressure_Loss",
            "Hypothesis_Master_Cylinder_Failure",
            "Hypothesis_Brake_Line_Leakage",
        ) and (signatures["low_pressure_under_braking"] or signatures["low_pressure_code_active"]):
            symptom_matched = True
            reason_parts.append(
                f"Pedal pressed ({sensor.get('pedal_position')}%) with low pressure ({sensor.get('brake_pressure')} bar vs {sensor.get('expected_brake_pressure')} bar illustrative)."
            )

        if h_name == "Hypothesis_ABS_Modulator_Failure" and (
            signatures["low_pressure_under_braking"] or signatures["abs_modulator_code_active"]
        ):
            symptom_matched = True
            reason_parts.append("ABS hydraulic modulator valve bypass/restriction can prevent line pressure build-up.")

        if h_name == "Hypothesis_Pedal_Sensor_Failure" and signatures["pedal_sensor_anomaly"]:
            symptom_matched = True
            reason_parts.append("Brake pedal sensor reading is missing, flagged FAULT, or SIM_BRAKE_PEDAL_SENSOR is active.")

        if h_name == "Hypothesis_Wheel_Speed_Sensor_Failure" and signatures["wheel_speed_anomaly"]:
            symptom_matched = True
            reason_parts.append("Wheel speed reading is missing/inconsistent or SIM_WHEEL_SPEED_SENSOR is active.")

        if h_name == "Hypothesis_ECU_Communication_Failure" and signatures["ecu_comm_anomaly"]:
            symptom_matched = True
            reason_parts.append("ABS ECU communication loss or SIM_ECU_COMMUNICATION code detected.")

        if h_name == "Hypothesis_Brake_Caliper_Failure" and signatures["vehicle_in_motion_during_braking"]:
            symptom_matched = True
            reason_parts.append("Vehicle remains in motion under braking input; mechanical caliper/pad effectiveness should be checked.")

        if not symptom_matched and not matching_codes:
            continue

        score = 0
        if matching_codes:
            score += 35
            reason_parts.append(f"Matched diagnostic code(s): {', '.join(matching_codes)}.")
        if symptom_matched:
            score += 25
        if linked_readings:
            score += 15
        if failure_modes:
            score += 10
        if sensor.get("brake_pressure") is None and "Pressure" in h_name:
            score = max(10, score - 15)

        uncertainty = "Medium-High Evidence" if score >= 70 else "Moderate Evidence" if score >= 45 else "Low Evidence (Needs Verification)"

        inspections = [
            {
                "component": comp,
                "recommended_inspection": _INSPECTION_GUIDANCE.get(
                    comp, f"Perform physical and diagnostic bench inspection of {comp}."
                ),
            }
            for comp in inspect_targets
        ]

        candidates.append({
            "hypothesis_id": h_name,
            "candidate_components": inspect_targets,
            "associated_failure_modes": failure_modes,
            "supporting_sensor_readings": linked_readings,
            "supporting_diagnostic_codes": matching_codes,
            "ontology_relationships": rel_paths[:12],
            "evidence_score": score,
            "uncertainty_level": uncertainty,
            "reason": " ".join(reason_parts),
            "missing_evidence": get_missing_evidence(sensor)[:3],
            "recommended_inspections": inspections,
            "confirmed_fault": False,
        })

    return candidates


def rank_fault_hypotheses(candidates: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(candidates, key=lambda c: (-c["evidence_score"], c["hypothesis_id"]))


def get_inspection_recommendations(ranked: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    recs: list[dict[str, Any]] = []
    for hyp in ranked:
        for item in hyp["recommended_inspections"]:
            comp = item["component"]
            if comp in seen:
                continue
            seen.add(comp)
            recs.append({
                "component": comp,
                "suspected_by_hypothesis": hyp["hypothesis_id"],
                "reason_for_suspicion": hyp["reason"],
                "recommended_inspection": item["recommended_inspection"],
                "investigation_status": "Inspection_Required_Not_Confirmed",
            })
    return recs


def analyze_braking_event(
    raw_sensor_payload: dict[str, Any],
    onto: LoadedOntology | None = None,
    graph: nx.DiGraph | None = None,
) -> dict[str, Any]:
    data = onto or load_ontology()
    g = graph or build_knowledge_graph(data)
    sensor = load_sensor_data(raw_sensor_payload, data)

    signatures = match_failure_signatures(sensor)
    candidates = identify_possible_faults(sensor, data, g)
    ranked = rank_fault_hypotheses(candidates)
    missing = get_missing_evidence(sensor)
    evidence = get_supporting_evidence(sensor)
    inspections = get_inspection_recommendations(ranked)

    insufficient = len(ranked) == 0
    detected_event = (
        "Insufficient Diagnostic Evidence"
        if insufficient
        else "Braking Response Anomaly — Multiple Candidate Hypotheses"
    )

    return {
        "scenario_id": sensor["scenario_id"],
        "vehicle_id": sensor["vehicle_id"],
        "timestamp": sensor["timestamp"],
        "detected_event": detected_event,
        "insufficient_evidence": insufficient,
        "signatures": signatures,
        "supporting_evidence": evidence,
        "ranked_hypotheses": ranked,
        "missing_evidence": missing,
        "inspection_recommendations": inspections,
        "scoring_methodology": _SCORING_METHODOLOGY,
        "safety_notice": (
            "Read-only synthetic decision-support prototype. Do not continue driving a vehicle with "
            "suspected brake failure; stop safely and seek qualified automotive inspection."
        ),
    }
