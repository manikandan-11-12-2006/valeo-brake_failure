# API Documentation

Base URL: `http://127.0.0.1:8000`

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/braking/health` | Verifies backend, OWL ontology, knowledge graph, and engine readiness. |
| `GET` | `/api/braking/ontology-summary` | Returns dynamic class, property, individual, and relationship counts. |
| `GET` | `/api/braking/components` | Lists all `Brake_Component` (and subclass `Brake_Sensor`) individuals. |
| `GET` | `/api/braking/knowledge-graph` | Returns NetworkX nodes and directed edges. |
| `GET` | `/api/braking/scenarios` | Lists the 5 synthetic diagnostic test scenarios. |
| `POST` | `/api/braking/simulate` | Validates synthetic sensor JSON and returns fault isolation analysis. |
| `POST` | `/api/braking/investigate` | Runs full root-cause investigation report. |
| `POST` | `/api/braking/ai-explanation` | Generates grounded engineering explanation via Groq (with deterministic fallback). |
