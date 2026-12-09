from __future__ import annotations

from typing import Any
import networkx as nx

from backend.ontology_loader import LoadedOntology, load_ontology


_CATEGORY_MAP = {
    "Vehicle": "Vehicle",
    "Braking_System": "System",
    "Vehicle_System": "System",
    "Brake_Component": "Component",
    "Brake_Sensor": "Sensor",
    "Electronic_Control_Unit": "ECU",
    "Software_Module": "Software",
    "Failure_Mode": "Failure Mode",
    "Diagnostic_Code": "Diagnostic Code",
    "Sensor_Reading": "Sensor Reading",
    "Fault_Hypothesis": "Fault Hypothesis",
    "Failure_Event": "Diagnostic Scenario",
}


def build_knowledge_graph(onto: LoadedOntology | None = None) -> nx.DiGraph:
    """Construct a directed NetworkX knowledge graph from the loaded OWL ontology."""
    data = onto or load_ontology()
    graph = nx.DiGraph()

    for ind in data.individuals:
        primary_class = ind["types"][0] if ind["types"] else "Unknown"
        category = _CATEGORY_MAP.get(primary_class, primary_class)
        graph.add_node(
            ind["name"],
            name=ind["name"],
            iri=ind["iri"],
            ontology_class=primary_class,
            all_types=ind["types"],
            category=category,
            label=ind["label"],
            data_properties=ind["data_properties"],
        )

    for rel in data.object_relationships:
        src, tgt, rel_name = rel["source"], rel["target"], rel["relationship"]
        if src in graph and tgt in graph:
            graph.add_edge(
                src,
                tgt,
                relationship=rel_name,
                source=src,
                target=tgt,
            )

    return graph


def get_component_neighbours(
    component_name: str, graph: nx.DiGraph | None = None
) -> dict[str, list[dict[str, str]]]:
    g = graph or build_knowledge_graph()
    if component_name not in g:
        return {"outgoing": [], "incoming": []}

    outgoing = [
        {"target": tgt, "relationship": g.edges[component_name, tgt]["relationship"]}
        for tgt in g.successors(component_name)
    ]
    incoming = [
        {"source": src, "relationship": g.edges[src, component_name]["relationship"]}
        for src in g.predecessors(component_name)
    ]
    return {"outgoing": outgoing, "incoming": incoming}


def get_component_dependencies(
    component_name: str, graph: nx.DiGraph | None = None
) -> list[str]:
    g = graph or build_knowledge_graph()
    if component_name not in g:
        return []
    return sorted(nx.descendants(g, component_name))


def get_connected_components(
    component_name: str, graph: nx.DiGraph | None = None
) -> list[str]:
    g = graph or build_knowledge_graph()
    if component_name not in g:
        return []
    undirected = g.to_undirected()
    return sorted(nx.node_connected_component(undirected, component_name))


def get_fault_relationships(graph: nx.DiGraph | None = None) -> list[dict[str, str]]:
    g = graph or build_knowledge_graph()
    fault_rels = {"hasFailureMode", "producesCode", "indicatesFault", "supportedBy", "requiresInspection"}
    results: list[dict[str, str]] = []
    for u, v, attrs in g.edges(data=True):
        if attrs.get("relationship") in fault_rels:
            results.append({
                "source": u,
                "relationship": attrs["relationship"],
                "target": v,
            })
    return results


def export_graph_data(graph: nx.DiGraph | None = None) -> dict[str, Any]:
    g = graph or build_knowledge_graph()
    nodes = [dict(attrs) for _, attrs in g.nodes(data=True)]
    edges = [dict(attrs) for _, _, attrs in g.edges(data=True)]
    return {
        "node_count": len(nodes),
        "edge_count": len(edges),
        "nodes": nodes,
        "edges": edges,
    }
