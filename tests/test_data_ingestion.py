import pytest

from backend.data_ingestion import (
    get_latest_sensor_data,
    load_sensor_data,
    validate_sensor_data,
)


def test_valid_synthetic_scenario_loads():
    sample = get_latest_sensor_data("BRAKE_FAILURE_001")
    normalized = load_sensor_data(sample)
    assert normalized["is_synthetic"] is True
    assert normalized["pedal_position"] == 80.0
    assert normalized["brake_pressure"] == 5.0


def test_invalid_input_rejected():
    bad = {
        "scenario_id": "BAD_001",
        "vehicle_id": "Vehicle_001",
        "timestamp": "not-a-timestamp",
        "vehicle_speed": -10,
        "wheel_speeds": {"front_left": 40},
        "diagnostic_codes": ["NON_EXISTENT_CODE"],
    }
    res = validate_sensor_data(bad)
    assert res["valid"] is False
    assert len(res["errors"]) >= 3
    with pytest.raises(ValueError):
        load_sensor_data(bad)


def test_missing_reading_not_treated_as_zero():
    sample = get_latest_sensor_data("INSUFFICIENT_EVIDENCE_005")
    normalized = load_sensor_data(sample)
    assert normalized["pedal_position"] is None
    assert normalized["brake_pressure"] is None
