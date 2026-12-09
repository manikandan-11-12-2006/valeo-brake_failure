# AutoTrace AI — Ontology Validation Report

**Project:** Valeo Braking System Fault Diagnosis Ontology  
**Namespace:** `https://valeo-ontology.netlify.app/ontology/braking-system#`  
**Firebase Project ID:** `valeo-braking-system-fault-diagnosis-ontology-081744`  
**Validation Date:** 2026-12-09

## 1. Entity Inventory Summary

| Category | Count |
|---|---:|
| Classes | 12 |
| Object Properties | 14 |
| Data Properties | 15 |
| Individuals | 55 |
| Object Property Assertions | 112 |
| Data Property Assertions | 55 |

## 2. Stage 12 Checklist Results

| # | Validation Rule | Result | Details |
|---:|---|---|---|
| 1 | Every individual has the correct RDF type | **PASS** | 55/55 individuals have valid `rdf:type` (`Untyped Individuals: 0`). |
| 2 | Every object-property assertion uses a resource/individual target | **PASS** | All 112 object-property assertions have `isLiteral: false` and IRI targets. |
| 3 | Every data-property assertion uses a literal value | **PASS** | All 55 data-property assertions have `isLiteral: true`. |
| 4 | All object properties have valid domains and ranges | **PASS (with preserved notes)** | All 14 object properties have existing entities as domains/ranges. See Section 3 for preserved schema notes. |
| 5 | All references point to existing ontology entities | **PASS** | `Broken References: 0`. |
| 6 | No duplicate individuals | **PASS** | All 55 individuals have unique IRIs under the project namespace. |
| 7 | No existing classes or properties accidentally deleted | **PASS** | All 12 original classes, 12 original object properties, 8 original data properties, and 12 original individuals were preserved. |
| 8 | Braking system connects to its components | **PASS** | `Braking_System_001` connects via `containsComponent` to all 10 components, and `Vehicle_001` connects via `hasSystem` to `Braking_System_001`. |
| 9 | Sensors connect to appropriate components | **PASS** | `hasSensor` and `monitors` link pedal, pressure, and all 4 wheel-speed sensors to their respective components. |
| 10 | Sensors send information to the ECU | **PASS** | All 7 sensors connect to `ABS_ECU` via `sendsDataTo`; `Braking_System_001` connects via `controlledBy` to `ABS_ECU`. |
| 11 | Diagnostic codes connect to fault hypotheses | **PASS** | `ABS_ECU` connects via `producesCode` to all 6 `SIM_*` diagnostic codes, and `indicatesFault` links codes to hypotheses. |
| 12 | Fault hypotheses connect to supporting evidence | **PASS** | All 8 `Fault_Hypothesis` individuals link to `Sensor_Reading` individuals via `supportedBy`. |
| 13 | Fault hypotheses identify components requiring inspection | **PASS** | All 8 `Fault_Hypothesis` individuals link to suspected components via `requiresInspection`. |

## 3. Observed Schema Notes & Limitations (Reported Without Silent Changes)

1. **Preserved `supportedBy` range:** In the existing project, `supportedBy` had `rdfs:range` set to `Brake_Component` instead of `Sensor_Reading`. Per the execution rule *"Do not silently change existing domain, range or datatype settings"*, this was preserved and not overwritten.
2. **Preserved `requiresInspection` range:** In the existing project, `requiresInspection` had `rdfs:range` set to `Brake_Sensor` (a subclass of `Brake_Component`) instead of `Brake_Component`. This was also preserved as-is.
3. **OWL 2 DL Reasoner:** Validation was performed structurally across the persisted Firebase RTDB graph and serialized outputs. No external Java OWL 2 DL reasoner (e.g., HermiT or Pellet) was executed in this Node/React environment.
