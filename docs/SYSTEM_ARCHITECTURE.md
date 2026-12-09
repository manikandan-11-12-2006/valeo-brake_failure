# System Architecture — AutoTrace AI

AutoTrace AI is an ontology-driven automotive braking fault diagnosis decision-support prototype.

## Data Flow

```text
Synthetic Sensor Data (JSON)
        ↓
Data Ingestion Layer (backend/data_ingestion.py)
        ↓
Ontology Loader (backend/ontology_loader.py — Owlready2 + RDFLib)
        ↓
Automotive Knowledge Graph (backend/knowledge_graph.py — NetworkX)
        ↓
Fault Isolation Engine (backend/fault_isolation_engine.py)
        ↓
Root Cause Investigator (backend/root_cause_investigator.py)
        ↓
AI Investigation Assistant (backend/groq_client.py)
        ↓
FastAPI Backend (backend/main.py)
        ↓
AutoTrace AI Frontend (frontend/app.py — Streamlit + Plotly)
```

## Components
- **Ontology:** `ontology/AutoTrace_Braking_System_Ontology.owl` (canonical RDF/XML OWL file, 529 triples).
- **Backend:** FastAPI + Owlready2 + RDFLib + NetworkX + Groq SDK.
- **Frontend:** Streamlit multi-page dashboard with interactive Plotly knowledge graph and Braking System Diagnosis workflow.
