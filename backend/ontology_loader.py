from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from owlready2 import World
from rdflib import Graph, Literal, RDF, RDFS, OWL, URIRef

EXPECTED_NAMESPACE = "https://valeo-ontology.netlify.app/ontology/braking-system#"
DEFAULT_OWL_PATH = Path(__file__).resolve().parent.parent / "ontology" / "AutoTrace_Braking_System_Ontology.owl"


@dataclass
class LoadedOntology:
    path: Path
    namespace: str
    classes: list[dict[str, Any]] = field(default_factory=list)
    object_properties: list[dict[str, Any]] = field(default_factory=list)
    data_properties: list[dict[str, Any]] = field(default_factory=list)
    individuals: list[dict[str, Any]] = field(default_factory=list)
    object_relationships: list[dict[str, str]] = field(default_factory=list)
    data_assertions: list[dict[str, Any]] = field(default_factory=list)
    missing_references: list[str] = field(default_factory=list)
    schema_warnings: list[str] = field(default_factory=list)


_CACHE: LoadedOntology | None = None


def _local_name(iri: str) -> str:
    if "#" in iri:
        return iri.rsplit("#", 1)[-1]
    if "/" in iri:
        return iri.rsplit("/", 1)[-1]
    return iri


def load_ontology(owl_path: str | Path | None = None, force_reload: bool = False) -> LoadedOntology:
    """Load and inspect the canonical OWL ontology using Owlready2 and RDFLib."""
    global _CACHE
    if _CACHE is not None and not force_reload and owl_path is None:
        return _CACHE

    resolved = Path(owl_path or os.getenv("AUTOTRACE_ONTOLOGY_PATH") or DEFAULT_OWL_PATH)
    if not resolved.is_absolute():
        resolved = Path(__file__).resolve().parent.parent / resolved
    if not resolved.exists():
        raise FileNotFoundError(f"Canonical OWL ontology not found at: {resolved}")

    # Load with Owlready2 in an isolated World so reloads are clean
    world = World()
    onto = world.get_ontology(f"file://{resolved.as_posix()}").load()

    # Load with RDFLib for complete triple-level inspection
    rdf_graph = Graph()
    rdf_graph.parse(str(resolved), format="xml")

    ontology_iris = list(rdf_graph.subjects(RDF.type, OWL.Ontology))
    detected_ns = str(ontology_iris[0]) if ontology_iris else EXPECTED_NAMESPACE.rstrip("#")
    if not detected_ns.endswith("#") and not detected_ns.endswith("/"):
        detected_ns = f"{detected_ns}#"

    classes_list: list[dict[str, Any]] = []
    for cls in sorted(onto.classes(), key=lambda c: c.name):
        parents = [p.name for p in cls.is_a if hasattr(p, "name") and p.name != "Thing"]
        classes_list.append({"name": cls.name, "iri": cls.iri, "parents": parents})

    obj_props_list: list[dict[str, Any]] = []
    for prop in sorted(onto.object_properties(), key=lambda p: p.name):
        domains = [d.name for d in prop.domain if hasattr(d, "name")]
        ranges = [r.name for r in prop.range if hasattr(r, "name")]
        obj_props_list.append({
            "name": prop.name,
            "iri": prop.iri,
            "domains": domains,
            "ranges": ranges,
        })

    data_props_list: list[dict[str, Any]] = []
    for prop in sorted(onto.data_properties(), key=lambda p: p.name):
        domains = [d.name for d in prop.domain if hasattr(d, "name")]
        ranges = [str(r) for r in prop.range]
        data_props_list.append({
            "name": prop.name,
            "iri": prop.iri,
            "domains": domains,
            "ranges": ranges,
        })

    known_entity_iris: set[str] = (
        {c["iri"] for c in classes_list}
        | {p["iri"] for p in obj_props_list}
        | {p["iri"] for p in data_props_list}
    )

    individuals_list: list[dict[str, Any]] = []
    obj_prop_iris = {p["iri"] for p in obj_props_list}
    data_prop_iris = {p["iri"] for p in data_props_list}

    for ind in sorted(onto.individuals(), key=lambda i: i.name):
        known_entity_iris.add(ind.iri)
        types = [t.name for t in ind.is_a if hasattr(t, "name")]
        labels = [str(l) for l in getattr(ind, "label", [])]
        comments = [str(c) for c in getattr(ind, "comment", [])]
        individuals_list.append({
            "name": ind.name,
            "iri": ind.iri,
            "types": types,
            "label": labels[0] if labels else ind.name,
            "comment": comments[0] if comments else "",
            "data_properties": {},
        })

    ind_by_iri = {i["iri"]: i for i in individuals_list}
    obj_relationships: list[dict[str, str]] = []
    data_assertions: list[dict[str, Any]] = []
    missing_refs: list[str] = []

    for s, p, o in rdf_graph:
        s_str, p_str = str(s), str(p)
        if s_str not in ind_by_iri:
            continue
        if p_str in obj_prop_iris:
            o_str = str(o)
            if isinstance(o, URIRef) and o_str not in known_entity_iris:
                missing_refs.append(f"{_local_name(s_str)} --{_local_name(p_str)}--> {o_str}")
            obj_relationships.append({
                "source": _local_name(s_str),
                "relationship": _local_name(p_str),
                "target": _local_name(o_str),
                "source_iri": s_str,
                "property_iri": p_str,
                "target_iri": o_str,
            })
        elif p_str in data_prop_iris:
            val: Any = str(o)
            dt = str(o.datatype) if isinstance(o, Literal) and o.datatype else "xsd:string"
            ind_by_iri[s_str]["data_properties"][_local_name(p_str)] = val
            data_assertions.append({
                "subject": _local_name(s_str),
                "property": _local_name(p_str),
                "value": val,
                "datatype": dt,
            })

    # Document known schema range notes without silently altering the ontology
    schema_warnings: list[str] = []
    for prop in obj_props_list:
        if prop["name"] == "supportedBy" and "Sensor_Reading" not in prop["ranges"]:
            schema_warnings.append(
                f"Property 'supportedBy' has range {prop['ranges']} in OWL (intended target: Sensor_Reading)."
            )
        if prop["name"] == "requiresInspection" and "Brake_Component" not in prop["ranges"]:
            schema_warnings.append(
                f"Property 'requiresInspection' has range {prop['ranges']} in OWL (intended target: Brake_Component; currently points to subclass Brake_Sensor)."
            )

    loaded = LoadedOntology(
        path=resolved,
        namespace=detected_ns,
        classes=classes_list,
        object_properties=obj_props_list,
        data_properties=data_props_list,
        individuals=individuals_list,
        object_relationships=obj_relationships,
        data_assertions=data_assertions,
        missing_references=sorted(set(missing_refs)),
        schema_warnings=schema_warnings,
    )
    if owl_path is None:
        _CACHE = loaded
    return loaded


def get_ontology_summary(onto: LoadedOntology | None = None) -> dict[str, Any]:
    data = onto or load_ontology()
    return {
        "ontology_path": str(data.path),
        "namespace": data.namespace,
        "counts": {
            "classes": len(data.classes),
            "object_properties": len(data.object_properties),
            "data_properties": len(data.data_properties),
            "individuals": len(data.individuals),
            "object_relationships": len(data.object_relationships),
            "data_assertions": len(data.data_assertions),
        },
        "classes": [c["name"] for c in data.classes],
        "object_properties": [p["name"] for p in data.object_properties],
        "data_properties": [p["name"] for p in data.data_properties],
        "missing_references": data.missing_references,
        "schema_warnings": data.schema_warnings,
    }


def get_individuals_by_class(class_name: str, onto: LoadedOntology | None = None) -> list[dict[str, Any]]:
    data = onto or load_ontology()
    # Include subclasses (e.g. Brake_Sensor is a subclass of Brake_Component)
    target_classes = {class_name}
    changed = True
    while changed:
        changed = False
        for c in data.classes:
            if any(p in target_classes for p in c["parents"]) and c["name"] not in target_classes:
                target_classes.add(c["name"])
                changed = True

    return [ind for ind in data.individuals if any(t in target_classes for t in ind["types"])]


def get_all_components(onto: LoadedOntology | None = None) -> list[dict[str, Any]]:
    data = onto or load_ontology()
    return get_individuals_by_class("Brake_Component", data)


def get_component_relationships(
    component_name: str, onto: LoadedOntology | None = None
) -> dict[str, list[dict[str, str]]]:
    data = onto or load_ontology()
    outgoing = [r for r in data.object_relationships if r["source"] == component_name]
    incoming = [r for r in data.object_relationships if r["target"] == component_name]
    return {"outgoing": outgoing, "incoming": incoming}


def get_failure_modes(onto: LoadedOntology | None = None) -> list[dict[str, Any]]:
    return get_individuals_by_class("Failure_Mode", onto)


def get_diagnostic_codes(onto: LoadedOntology | None = None) -> list[dict[str, Any]]:
    return get_individuals_by_class("Diagnostic_Code", onto)


if __name__ == "__main__":
    summary = get_ontology_summary()
    print("=== AutoTrace AI Ontology Summary ===")
    print(f"Namespace : {summary['namespace']}")
    print(f"Counts    : {summary['counts']}")
    print(f"Warnings  : {summary['schema_warnings']}")
    print(f"Missing   : {summary['missing_references']}")
