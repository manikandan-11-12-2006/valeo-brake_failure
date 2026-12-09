from __future__ import annotations

from datetime import datetime
from typing import Any

from backend.ontology_loader import LoadedOntology, get_diagnostic_codes, load_ontology


SYNTHETIC_SCENARIOS: dict[str, dict[str, Any]] = {
    "BRAKE_FAILURE_001": {
        "scenario_id": "BRAKE_FAILURE_001",
        "title": "Scenario 1: Low Brake Pressure (Synthetic)",
        "description": (
            "Illustrative simulation: Vehicle moving at 40 km/h, pedal pressed to 80%, "
            "observed brake pressure is only 5 bar vs 30 bar illustrative expected pressure."
        ),
        "vehicle_id": "Vehicle_001",
        "timestamp": "2026-12-09T10:00:00",
        "vehicle_speed": 40.0,
        "pedal_position": 80.0,
        "brake_pressure": 5.0,
        "expected_brake_pressure": 30.0,
        "wheel_speeds": {
            "front_left": 40.0,
            "front_right": 40.0,
            "rear_left": 40.0,
            "rear_right": 40.0,
        },
        "sensor_status": "NORMAL",
        "diagnostic_codes": ["SIM_LOW_BRAKE_PRESSURE"],
        "is_synthetic": True,
    },
    "PEDAL_SENSOR_ISSUE_002": {
        "scenario_id": "PEDAL_SENSOR_ISSUE_002",
        "title": "Scenario 2: Brake Pedal Sensor Issue (Synthetic)",
        "description": (
            "Illustrative simulation: Brake pedal position reading is missing (None) while "
            "the ECU reports SIM_BRAKE_PEDAL_SENSOR."
        ),
        "vehicle_id": "Vehicle_001",
        "timestamp": "2026-12-09T10:05:00",
        "vehicle_speed": 40.0,
        "pedal_position": None,
        "brake_pressure": 4.0,
        "expected_brake_pressure": 30.0,
        "wheel_speeds": {
            "front_left": 40.0,
            "front_right": 40.0,
            "rear_left": 40.0,
            "rear_right": 40.0,
        },
        "sensor_status": "FAULT",
        "diagnostic_codes": ["SIM_BRAKE_PEDAL_SENSOR"],
        "is_synthetic": True,
    },
    "WHEEL_SPEED_ISSUE_003": {
        "scenario_id": "WHEEL_SPEED_ISSUE_003",
        "title": "Scenario 3: Wheel Speed Sensor Issue (Synthetic)",
        "description": (
            "Illustrative simulation: Front-left wheel speed reading is missing while "
            "remaining three wheels report 40 km/h and SIM_WHEEL_SPEED_SENSOR is active."
        ),
        "vehicle_id": "Vehicle_001",
        "timestamp": "2026-12-09T10:10:00",
        "vehicle_speed": 40.0,
        "pedal_position": 75.0,
        "brake_pressure": 22.0,
        "expected_brake_pressure": 30.0,
        "wheel_speeds": {
            "front_left": None,
            "front_right": 40.0,
            "rear_left": 40.0,
            "rear_right": 40.0,
        },
        "sensor_status": "DEGRADED",
        "diagnostic_codes": ["SIM_WHEEL_SPEED_SENSOR"],
        "is_synthetic": True,
    },
    "ECU_COMM_ISSUE_004": {
        "scenario_id": "ECU_COMM_ISSUE_004",
        "title": "Scenario 4: ABS ECU Communication Issue (Synthetic)",
        "description": (
            "Illustrative simulation: ABS ECU communication fault code SIM_ECU_COMMUNICATION "
            "observed with incomplete sensor status."
        ),
        "vehicle_id": "Vehicle_001",
        "timestamp": "2026-12-09T10:15:00",
        "vehicle_speed": 45.0,
        "pedal_position": 80.0,
        "brake_pressure": None,
        "expected_brake_pressure": 30.0,
        "wheel_speeds": {
            "front_left": 45.0,
            "front_right": 45.0,
            "rear_left": 45.0,
            "rear_right": 45.0,
        },
        "sensor_status": "COMM_LOST",
        "diagnostic_codes": ["SIM_ECU_COMMUNICATION"],
        "is_synthetic": True,
    },
    "INSUFFICIENT_EVIDENCE_005": {
        "scenario_id": "INSUFFICIENT_EVIDENCE_005",
        "title": "Scenario 5: Insufficient Diagnostic Evidence (Synthetic)",
        "description": (
            "Illustrative simulation: Pedal position and brake pressure readings are both missing, "
            "and no diagnostic codes are present."
        ),
        "vehicle_id": "Vehicle_001",
        "timestamp": "2026-12-09T10:20:00",
        "vehicle_speed": 40.0,
        "pedal_position": None,
        "brake_pressure": None,
        "expected_brake_pressure": 30.0,
        "wheel_speeds": {
            "front_left": 40.0,
            "front_right": None,
            "rear_left": 40.0,
            "rear_right": None,
        },
        "sensor_status": "UNKNOWN",
        "diagnostic_codes": [],
        "is_synthetic": True,
    },
}


def get_synthetic_scenarios() -> list[dict[str, Any]]:
    return list(SYNTHETIC_SCENARIOS.values())


def get_latest_sensor_data(scenario_id: str = "BRAKE_FAILURE_001") -> dict[str, Any]:
    if scenario_id not in SYNTHETIC_SCENARIOS:
        raise KeyError(f"Unknown synthetic scenario: {scenario_id}")
    return dict(SYNTHETIC_SCENARIOS[scenario_id])


def validate_sensor_data(
    payload: dict[str, Any], onto: LoadedOntology | None = None
) -> dict[str, Any]:
    """Validate synthetic sensor data without treating missing values as zero."""
    errors: list[str] = []
    warnings: list[str] = []

    required_fields = ["scenario_id", "vehicle_id", "timestamp", "wheel_speeds"]
    for req in required_fields:
        if req not in payload or payload[req] is None:
            errors.append(f"Missing required field: '{req}'")

    # Validate ISO timestamp
    ts = payload.get("timestamp")
    if isinstance(ts, str):
        try:
            datetime.fromisoformat(ts.replace("Z", "+00:00"))
        except ValueError:
            errors.append(f"Invalid ISO timestamp: '{ts}'")
    elif ts is not None:
        errors.append("Field 'timestamp' must be an ISO-8601 string")

    # Validate numeric fields (None is allowed as missing evidence, but non-numeric or negative is invalid)
    numeric_bounds = {
        "vehicle_speed": (0.0, 400.0),
        "pedal_position": (0.0, 100.0),
        "brake_pressure": (0.0, 300.0),
        "expected_brake_pressure": (0.0, 300.0),
    }
    for field_name, (low, high) in numeric_bounds.items():
        val = payload.get(field_name)
        if val is None:
            warnings.append(f"Missing sensor reading: '{field_name}' (not treated as 0)")
            continue
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            errors.append(f"Invalid numeric value for '{field_name}': {val!r}")
        elif val < low or val > high:
            errors.append(f"Out-of-range value for '{field_name}': {val} (expected {low}..{high})")

    # Validate unit if provided
    units = payload.get("units")
    if isinstance(units, dict):
        expected_units = {"vehicle_speed": "km/h", "pedal_position": "%", "brake_pressure": "bar"}
        for k, exp in expected_units.items():
            if k in units and units[k] != exp:
                errors.append(f"Unexpected unit for '{k}': '{units[k]}' (expected '{exp}')")

    # Validate wheel speeds
    ws = payload.get("wheel_speeds")
    if isinstance(ws, dict):
        for corner in ("front_left", "front_right", "rear_left", "rear_right"):
            wval = ws.get(corner)
            if wval is None:
                warnings.append(f"Missing wheel speed reading: '{corner}'")
            elif isinstance(wval, bool) or not isinstance(wval, (int, float)) or wval < 0:
                errors.append(f"Invalid wheel speed for '{corner}': {wval!r}")
    elif ws is not None:
        errors.append("Field 'wheel_speeds' must be an object")

    # Validate diagnostic codes against ontology
    codes = payload.get("diagnostic_codes", [])
    if not isinstance(codes, list):
        errors.append("Field 'diagnostic_codes' must be a list of strings")
    else:
        data = onto or load_ontology()
        known_codes = {c["name"] for c in get_diagnostic_codes(data)}
        for code in codes:
            if code not in known_codes:
                errors.append(f"Invalid or unknown diagnostic code reference: '{code}'")

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
    }


def normalize_sensor_data(payload: dict[str, Any]) -> dict[str, Any]:
    """Normalize validated sensor data while preserving None for missing readings."""
    ws = payload.get("wheel_speeds") or {}
    return {
        "scenario_id": str(payload["scenario_id"]),
        "vehicle_id": str(payload["vehicle_id"]),
        "timestamp": str(payload["timestamp"]),
        "vehicle_speed": float(payload["vehicle_speed"]) if payload.get("vehicle_speed") is not None else None,
        "pedal_position": float(payload["pedal_position"]) if payload.get("pedal_position") is not None else None,
        "brake_pressure": float(payload["brake_pressure"]) if payload.get("brake_pressure") is not None else None,
        "expected_brake_pressure": (
            float(payload["expected_brake_pressure"])
            if payload.get("expected_brake_pressure") is not None
            else 30.0
        ),
        "wheel_speeds": {
            corner: (float(ws[corner]) if ws.get(corner) is not None else None)
            for corner in ("front_left", "front_right", "rear_left", "rear_right")
        },
        "sensor_status": str(payload.get("sensor_status") or "UNKNOWN"),
        "diagnostic_codes": list(payload.get("diagnostic_codes") or []),
        "is_synthetic": True,
        "disclaimer": "Synthetic demonstration values only — not live vehicle telemetry or OEM thresholds.",
    }


def load_sensor_data(payload: dict[str, Any], onto: LoadedOntology | None = None) -> dict[str, Any]:
    validation = validate_sensor_data(payload, onto)
    if not validation["valid"]:
        raise ValueError("; ".join(validation["errors"]))
    normalized = normalize_sensor_data(payload)
    normalized["validation_warnings"] = validation["warnings"]
    return normalized
