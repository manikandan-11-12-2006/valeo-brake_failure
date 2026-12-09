from __future__ import annotations

from typing import Any
import networkx as nx

from backend.fault_isolation_engine import analyze_braking_event
from backend.knowledge_graph import build_knowledge_graph
from backend.ontology_loader import LoadedOntology, get_all_components, load_ontology


def investigate_root_cause(
    sensor_payload: dict[str, Any],
    onto: LoadedOntology | None = None,
    graph: nx.DiGraph | None = None,
) -> dict[str, Any]:
    """Combine ontology traversal, knowledge graph, and fault isolation into an engineering report."""
    data = onto or load_ontology()
    g = graph or build_knowledge_graph(data)
    analysis = analyze_braking_event(sensor_payload, data, g)

    all_components = [c["name"] for c in get_all_components(data)]
    ranked = analysis["ranked_hypotheses"]

    candidate_failure_modes: list[str] = []
    for hyp in ranked:
        for fm in hyp["associated_failure_modes"]:
            if fm not in candidate_failure_modes:
                candidate_failure_modes.append(fm)

    # Identify any contradictory signals (e.g., pedal sensor NORMAL while pressure is critically low)
    contradictory: list[str] = []
    ev = analysis["supporting_evidence"]
    if ev.get("sensor_status") == "NORMAL" and ev.get("actual_brake_pressure_bar") is not None:
        if ev["actual_brake_pressure_bar"] < (ev.get("expected_brake_pressure_bar") or 30.0) * 0.5:
            contradictory.append(
                "Sensor status reports NORMAL despite low hydraulic pressure under braking input."
            )

    return {
        "detected_event": analysis["detected_event"],
        "insufficient_evidence": analysis["insufficient_evidence"],
        "vehicle_condition": {
            "vehicle_id": analysis["vehicle_id"],
            "scenario_id": analysis["scenario_id"],
            "timestamp": analysis["timestamp"],
            "vehicle_speed_kmh": ev.get("vehicle_speed_kmh"),
            "pedal_position_pct": ev.get("pedal_position_pct"),
            "brake_pressure_bar": ev.get("actual_brake_pressure_bar"),
            "expected_brake_pressure_bar": ev.get("expected_brake_pressure_bar"),
            "is_synthetic": True,
        },
        "available_sensor_evidence": ev,
        "relevant_braking_components": all_components,
        "candidate_failure_modes": candidate_failure_modes,
        "ranked_fault_hypotheses": ranked,
        "supporting_evidence": ev,
        "contradictory_evidence": contradictory,
        "missing_evidence": analysis["missing_evidence"],
        "recommended_inspections": analysis["inspection_recommendations"],
        "scoring_methodology": analysis["scoring_methodology"],
        "diagnostic_limitations": [
            "All sensor readings and SIM_* diagnostic codes are synthetic demonstration values.",
            "Heuristic evidence scores are NOT calibrated failure probabilities.",
            "No component is declared physically defective without validated bench/vehicle inspection.",
            *data.schema_warnings,
        ],
        "safety_notice": analysis["safety_notice"],
    }
