# Project Limitations & Safety Constraints

1. **Workspace Path Difference:** `C:\Users\mgopalak\Documents\AutoTrace_AI` was not present on this machine; all modules were implemented in `d:\ontology\AutoTrace_AI` alongside the exported ontology.
2. **Synthetic Data Only:** All sensor readings, expected pressure thresholds (e.g., `30 bar`), and `SIM_*` diagnostic codes are illustrative demonstration values, not OEM vehicle specifications or live telemetry.
3. **Read-Only Decision Support:** The prototype never connects to vehicle CAN buses, never commands braking actuators, and never disables ABS or safety systems.
4. **Heuristic Scoring:** Evidence scores (`0–100`) rank candidate hypotheses transparently and are not calibrated statistical probabilities.
5. **Preserved Ontology Schema Notes:** `supportedBy` and `requiresInspection` retain their original OWL range declarations (`Brake_Component` and `Brake_Sensor`) without silent alteration.
