from backend.data_ingestion import get_latest_sensor_data
from backend.fault_isolation_engine import analyze_braking_event
from backend.groq_client import generate_ai_explanation
from backend.root_cause_investigator import investigate_root_cause


def test_low_brake_pressure_returns_multiple_hypotheses():
    scenario = get_latest_sensor_data("BRAKE_FAILURE_001")
    result = analyze_braking_event(scenario)
    hyps = result["ranked_hypotheses"]
    assert result["insufficient_evidence"] is False
    assert len(hyps) >= 4
    assert all(h["confirmed_fault"] is False for h in hyps)
    assert len(result["missing_evidence"]) >= 2
    assert len(result["inspection_recommendations"]) >= 4


def test_insufficient_evidence_scenario():
    scenario = get_latest_sensor_data("INSUFFICIENT_EVIDENCE_005")
    result = analyze_braking_event(scenario)
    assert result["insufficient_evidence"] is True
    assert result["ranked_hypotheses"] == []
    assert "Insufficient" in result["detected_event"]


def test_ai_explanation_grounded_on_insufficient_evidence():
    scenario = get_latest_sensor_data("INSUFFICIENT_EVIDENCE_005")
    inv = investigate_root_cause(scenario)
    ai = generate_ai_explanation(inv)
    assert "explanation" in ai
    assert "insufficient" in ai["explanation"].lower() or "not enough evidence" in ai["explanation"].lower()
