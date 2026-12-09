from __future__ import annotations

import os
import sys
from pathlib import Path

import httpx
import networkx as nx
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.data_ingestion import get_synthetic_scenarios
from backend.groq_client import generate_ai_explanation
from backend.knowledge_graph import build_knowledge_graph, export_graph_data
from backend.ontology_loader import get_all_components, get_ontology_summary
from backend.root_cause_investigator import investigate_root_cause

API_BASE = os.getenv("AUTOTRACE_API_URL", "http://127.0.0.1:8000")

st.set_page_config(
    page_title="AutoTrace AI — Valeo Braking Fault Diagnosis",
    page_icon="🚗",
    layout="wide",
)


def _plot_knowledge_graph(graph: nx.DiGraph) -> go.Figure:
    pos = nx.spring_layout(graph, k=0.95, seed=42)
    edge_x, edge_y = [], []
    for u, v in graph.edges():
        x0, y0 = pos[u]
        x1, y1 = pos[v]
        edge_x.extend([x0, x1, None])
        edge_y.extend([y0, y1, None])

    edge_trace = go.Scatter(
        x=edge_x,
        y=edge_y,
        line=dict(width=1, color="#94a3b8"),
        hoverinfo="none",
        mode="lines",
    )

    color_map = {
        "Vehicle": "#0f172a",
        "System": "#0284c7",
        "Component": "#d97706",
        "Sensor": "#16a34a",
        "ECU": "#2563eb",
        "Software": "#0d9488",
        "Failure Mode": "#dc2626",
        "Diagnostic Code": "#ea580c",
        "Sensor Reading": "#65a30d",
        "Fault Hypothesis": "#7c3aed",
        "Diagnostic Scenario": "#be185d",
    }

    node_x, node_y, texts, colors = [], [], [], []
    for node, attrs in graph.nodes(data=True):
        x, y = pos[node]
        node_x.append(x)
        node_y.append(y)
        cat = attrs.get("category", "Unknown")
        colors.append(color_map.get(cat, "#475569"))
        texts.append(f"{node}<br>Class: {attrs.get('ontology_class')} ({cat})")

    node_trace = go.Scatter(
        x=node_x,
        y=node_y,
        mode="markers+text",
        text=[n for n in graph.nodes()],
        textposition="top center",
        textfont=dict(size=9),
        hovertext=texts,
        hoverinfo="text",
        marker=dict(size=14, color=colors, line=dict(width=1.5, color="#ffffff")),
    )

    fig = go.Figure(
        data=[edge_trace, node_trace],
        layout=go.Layout(
            showlegend=False,
            hovermode="closest",
            margin=dict(b=10, l=10, r=10, t=10),
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            height=520,
        ),
    )
    return fig


def _run_investigation(scenario: dict) -> tuple[dict, dict]:
    try:
        with httpx.Client(timeout=10.0) as client:
            inv_res = client.post(f"{API_BASE}/api/braking/investigate", json=scenario)
            inv_res.raise_for_status()
            inv = inv_res.json()
            ai_res = client.post(
                f"{API_BASE}/api/braking/ai-explanation",
                json={"investigation": inv},
            )
            ai_res.raise_for_status()
            return inv, ai_res.json()
    except Exception:
        # Local in-process fallback if FastAPI server isn't started separately
        inv = investigate_root_cause(scenario)
        ai = generate_ai_explanation(inv)
        return inv, ai


st.sidebar.title("AutoTrace AI")
st.sidebar.caption("Valeo Ontology-Driven Fault Diagnosis")
page = st.sidebar.radio(
    "Navigation",
    [
        "Braking System Diagnosis",
        "Dashboard",
        "Knowledge Graph",
        "Ontology Explorer",
    ],
)

if page == "Dashboard":
    st.title("AutoTrace AI — System Overview")
    summary = get_ontology_summary()
    cols = st.columns(5)
    cols[0].metric("Classes", summary["counts"]["classes"])
    cols[1].metric("Object Properties", summary["counts"]["object_properties"])
    cols[2].metric("Data Properties", summary["counts"]["data_properties"])
    cols[3].metric("Individuals", summary["counts"]["individuals"])
    cols[4].metric("Object Relations", summary["counts"]["object_relationships"])
    st.info(f"Canonical OWL Namespace: `{summary['namespace']}`")
    if summary["schema_warnings"]:
        with st.expander("Schema Observations (Preserved Without Silent Changes)"):
            for w in summary["schema_warnings"]:
                st.warning(w)

elif page == "Knowledge Graph":
    st.title("Braking System Knowledge Graph")
    graph = build_knowledge_graph()
    data = export_graph_data(graph)
    st.caption(f"Nodes: {data['node_count']} | Directed Edges: {data['edge_count']}")
    st.plotly_chart(_plot_knowledge_graph(graph), use_container_width=True)

elif page == "Ontology Explorer":
    st.title("Ontology Component Explorer")
    comps = get_all_components()
    df = pd.DataFrame(
        [
            {
                "Component": c["name"],
                "Types": ", ".join(c["types"]),
                "Label": c["label"],
                "Description": c["comment"],
            }
            for c in comps
        ]
    )
    st.dataframe(df, use_container_width=True)

else:
    st.title("Braking System Diagnosis")
    st.warning(
        "SYNTHETIC PROTOTYPE NOTICE: All sensor values and SIM_* diagnostic codes below are "
        "illustrative simulation data, NOT live vehicle telemetry or OEM safety thresholds."
    )

    scenarios = get_synthetic_scenarios()
    scenario_map = {s["title"]: s for s in scenarios}
    selected_title = st.selectbox("Select Synthetic Diagnostic Scenario", list(scenario_map.keys()))
    scenario = scenario_map[selected_title]
    st.caption(scenario["description"])

    # A. Vehicle Status
    st.subheader("A. Vehicle Status (Synthetic Demonstration Data)")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric(
        "Vehicle Speed",
        f"{scenario['vehicle_speed']} km/h" if scenario["vehicle_speed"] is not None else "MISSING",
    )
    c2.metric(
        "Brake Pedal Position",
        f"{scenario['pedal_position']} %" if scenario["pedal_position"] is not None else "MISSING",
    )
    c3.metric(
        "Brake Pressure (Actual / Exp.)",
        (
            f"{scenario['brake_pressure']} / {scenario['expected_brake_pressure']} bar"
            if scenario["brake_pressure"] is not None
            else f"MISSING / {scenario['expected_brake_pressure']} bar"
        ),
    )
    c4.metric("Sensor Status", scenario["sensor_status"])

    ws = scenario["wheel_speeds"]
    st.write(
        "**Wheel Speeds (km/h):** "
        + " | ".join(
            f"{k}: `{v if v is not None else 'MISSING'}`" for k, v in ws.items()
        )
        + f" | **Active Codes:** `{scenario['diagnostic_codes']}`"
    )

    if st.button("RUN BRAKING DIAGNOSTIC", type="primary"):
        with st.spinner("Running ontology reasoning, knowledge graph traversal, and fault isolation..."):
            try:
                inv, ai = _run_investigation(scenario)
                st.session_state["last_inv"] = inv
                st.session_state["last_ai"] = ai
            except Exception as exc:
                st.error(f"Diagnostic execution failed: {exc}")

    if "last_inv" in st.session_state:
        inv = st.session_state["last_inv"]
        ai = st.session_state["last_ai"]

        # B. Braking System Knowledge Graph
        st.subheader("B. Braking System Knowledge Graph")
        graph = build_knowledge_graph()
        st.plotly_chart(_plot_knowledge_graph(graph), use_container_width=True)

        # C. Diagnostic Investigation
        st.subheader("C. Diagnostic Investigation")
        st.write(f"**Detected Event:** {inv['detected_event']}")
        st.caption(f"Scoring Methodology: {inv['scoring_methodology']}")

        hyps = inv["ranked_fault_hypotheses"]
        if not hyps:
            st.error("Insufficient diagnostic evidence to isolate a candidate component fault.")
        else:
            hyp_df = pd.DataFrame(
                [
                    {
                        "Hypothesis": h["hypothesis_id"],
                        "Evidence Score": f"{h['evidence_score']}/100",
                        "Uncertainty": h["uncertainty_level"],
                        "Candidate Components": ", ".join(h["candidate_components"]),
                        "Failure Modes": ", ".join(h["associated_failure_modes"]),
                        "Codes": ", ".join(h["supporting_diagnostic_codes"]),
                    }
                    for h in hyps
                ]
            )
            st.dataframe(hyp_df, use_container_width=True)

        with st.expander("Missing Diagnostic Evidence"):
            for m in inv["missing_evidence"]:
                st.write(f"- {m}")

        # D. Inspection Recommendations
        st.subheader("D. Inspection Recommendations")
        if inv["recommended_inspections"]:
            insp_df = pd.DataFrame(inv["recommended_inspections"])
            st.dataframe(insp_df, use_container_width=True)
        else:
            st.info("No component inspections generated; collect missing sensor telemetry first.")

        # E. AI Explanation
        st.subheader("E. AI Explanation")
        st.caption(f"Provider: `{ai['provider']}` | Model: `{ai['model']}`")
        st.markdown(ai["explanation"])
