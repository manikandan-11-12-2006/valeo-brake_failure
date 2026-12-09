from fastapi.testclient import TestClient

from backend.data_ingestion import get_latest_sensor_data
from backend.main import app

client = TestClient(app)


def test_health_and_summary_endpoints():
    r_health = client.get("/api/braking/health")
    assert r_health.status_code == 200
    body = r_health.json()
    assert body["ontology_loaded"] is True
    assert body["knowledge_graph_available"] is True

    r_sum = client.get("/api/braking/ontology-summary")
    assert r_sum.status_code == 200
    assert r_sum.json()["counts"]["classes"] == 12

    r_comp = client.get("/api/braking/components")
    assert r_comp.status_code == 200
    assert r_comp.json()["count"] >= 10

    r_kg = client.get("/api/braking/knowledge-graph")
    assert r_kg.status_code == 200
    assert r_kg.json()["node_count"] == 55

    r_scen = client.get("/api/braking/scenarios")
    assert r_scen.status_code == 200
    assert r_scen.json()["count"] == 5


def test_simulate_investigate_and_ai_endpoints():
    payload = get_latest_sensor_data("BRAKE_FAILURE_001")
    r_sim = client.post("/api/braking/simulate", json=payload)
    assert r_sim.status_code == 200
    assert len(r_sim.json()["ranked_hypotheses"]) >= 4

    r_inv = client.post("/api/braking/investigate", json=payload)
    assert r_inv.status_code == 200
    inv = r_inv.json()
    assert len(inv["recommended_inspections"]) >= 4

    r_ai = client.post("/api/braking/ai-explanation", json={"investigation": inv})
    assert r_ai.status_code == 200
    assert len(r_ai.json()["explanation"]) > 50


def test_invalid_simulation_returns_400():
    bad = {
        "scenario_id": "BAD",
        "vehicle_id": "Vehicle_001",
        "timestamp": "invalid-ts",
        "wheel_speeds": {"front_left": 40.0},
        "diagnostic_codes": ["UNKNOWN_CODE"],
    }
    r = client.post("/api/braking/simulate", json=bad)
    assert r.status_code == 400
