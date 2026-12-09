from backend.ontology_loader import (
    EXPECTED_NAMESPACE,
    get_all_components,
    get_component_relationships,
    get_diagnostic_codes,
    get_failure_modes,
    get_ontology_summary,
    load_ontology,
)


def test_ontology_loads_and_namespace_matches():
    onto = load_ontology(force_reload=True)
    assert onto.namespace == EXPECTED_NAMESPACE
    assert len(onto.classes) == 12
    assert len(onto.object_properties) == 14
    assert len(onto.data_properties) == 15
    assert len(onto.individuals) == 55
    assert onto.missing_references == []


def test_ontology_queries_and_relationships():
    summary = get_ontology_summary()
    assert summary["counts"]["object_relationships"] == 112
    comps = {c["name"] for c in get_all_components()}
    assert "Master_Cylinder" in comps
    assert "Brake_Pedal_Sensor" in comps
    rels = get_component_relationships("Braking_System_001")
    assert any(r["relationship"] == "containsComponent" for r in rels["outgoing"])
    assert len(get_failure_modes()) == 12
    assert len(get_diagnostic_codes()) == 6
