from backend.knowledge_graph import (
    build_knowledge_graph,
    export_graph_data,
    get_component_dependencies,
    get_component_neighbours,
    get_connected_components,
    get_fault_relationships,
)


def test_knowledge_graph_construction():
    g = build_knowledge_graph()
    assert g.number_of_nodes() == 55
    assert g.number_of_edges() == 112
    data = export_graph_data(g)
    assert data["node_count"] == 55
    assert data["edge_count"] == 112


def test_graph_traversal_helpers():
    g = build_knowledge_graph()
    neigh = get_component_neighbours("Braking_System_001", g)
    assert len(neigh["outgoing"]) >= 10
    deps = get_component_dependencies("Vehicle_001", g)
    assert "Braking_System_001" in deps
    assert "Master_Cylinder" in deps
    conn = get_connected_components("ABS_ECU", g)
    assert "Braking_System_001" in conn
    fault_rels = get_fault_relationships(g)
    assert any(r["relationship"] == "indicatesFault" for r in fault_rels)
