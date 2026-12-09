# Ontology Integration

- **Canonical File:** `ontology/AutoTrace_Braking_System_Ontology.owl` (backup preserved at `ontology/AutoTrace_Braking_System_Ontology.owl.bak`).
- **Namespace:** `https://valeo-ontology.netlify.app/ontology/braking-system#`
- **Counts (computed dynamically by `ontology_loader.py`):**
  - Classes: `12`
  - Object Properties: `14`
  - Data Properties: `15`
  - Individuals: `55`
  - Object-Property Relationships: `112`
  - Data-Property Assertions: `55`
  - Missing References: `0`

## Preserved Schema Notes
Two existing property-range definitions from the exported ontology were preserved without silent modification:
1. `supportedBy` has `rdfs:range` `Brake_Component` (intended target: `Sensor_Reading`).
2. `requiresInspection` has `rdfs:range` `Brake_Sensor` (intended target: `Brake_Component`).
