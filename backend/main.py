from __future__ import annotations

from pathlib import Path
from typing import Any
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from backend.data_ingestion import get_synthetic_scenarios
from backend.fault_isolation_engine import analyze_braking_event
from backend.groq_client import generate_ai_explanation
from backend.knowledge_graph import build_knowledge_graph, export_graph_data
from backend.ontology_loader import (
    get_all_components,
    get_ontology_summary,
    load_ontology,
)
from backend.root_cause_investigator import investigate_root_cause

app = FastAPI(
    title="AutoTrace AI — Automotive Braking Fault Diagnosis API",
    version="1.0.0",
    description="Ontology-driven automotive braking fault isolation and decision-support API.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class WheelSpeedsInput(BaseModel):
    front_left: float | None = None
    front_right: float | None = None
    rear_left: float | None = None
    rear_right: float | None = None


class SensorSimulationRequest(BaseModel):
    scenario_id: str = Field(default="BRAKE_FAILURE_001")
    vehicle_id: str = Field(default="Vehicle_001")
    timestamp: str = Field(default="2026-12-09T10:00:00")
    vehicle_speed: float | None = None
    pedal_position: float | None = None
    brake_pressure: float | None = None
    expected_brake_pressure: float | None = 30.0
    wheel_speeds: WheelSpeedsInput
    sensor_status: str = "NORMAL"
    diagnostic_codes: list[str] = Field(default_factory=list)
    units: dict[str, str] | None = None


class AIExplanationRequest(BaseModel):
    investigation: dict[str, Any]


@app.get("/", include_in_schema=False)
def serve_frontend() -> FileResponse:
    html_path = Path(__file__).resolve().parent.parent / "frontend" / "index.html"
    return FileResponse(html_path)


@app.get("/api/braking/health")
def braking_health() -> dict[str, Any]:
    try:
        onto = load_ontology()
        graph = build_knowledge_graph(onto)
        return {
            "status": "ok",
            "backend_running": True,
            "ontology_loaded": len(onto.classes) > 0,
            "knowledge_graph_available": graph.number_of_nodes() > 0,
            "fault_isolation_engine_available": True,
            "namespace": onto.namespace,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Health check failed: {exc}") from exc


@app.get("/api/braking/ontology-summary")
def ontology_summary() -> dict[str, Any]:
    try:
        return get_ontology_summary()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/api/braking/components")
def braking_components() -> dict[str, Any]:
    try:
        comps = get_all_components()
        return {"count": len(comps), "components": comps}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/api/braking/knowledge-graph")
def braking_knowledge_graph() -> dict[str, Any]:
    try:
        return export_graph_data()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/api/braking/scenarios")
def braking_scenarios() -> dict[str, Any]:
    scenarios = get_synthetic_scenarios()
    return {"count": len(scenarios), "scenarios": scenarios}


@app.post("/api/braking/simulate")
def simulate_braking(req: SensorSimulationRequest) -> dict[str, Any]:
    try:
        return analyze_braking_event(req.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/braking/investigate")
def investigate_braking(req: SensorSimulationRequest) -> dict[str, Any]:
    try:
        return investigate_root_cause(req.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/braking/ai-explanation")
def ai_explanation(req: AIExplanationRequest) -> dict[str, Any]:
    try:
        return generate_ai_explanation(req.investigation)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
