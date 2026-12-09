# Fault Isolation Logic

The deterministic fault isolation engine (`backend/fault_isolation_engine.py`) evaluates synthetic sensor payloads in 5 stages:

1. **Validation & Normalization:** Rejects invalid types/timestamps/unknown diagnostic codes and preserves `None` for missing readings (never treating missing as `0`).
2. **Signature Matching:** Checks low pressure under braking (`pedal_position >= 50%` and `brake_pressure < 0.5 * expected_brake_pressure`), pedal sensor anomalies, wheel speed spread/missing corners, and ECU communication loss.
3. **Ontology Traversal:** Queries `Fault_Hypothesis` individuals, `indicatesFault` diagnostic code links, `supportedBy` sensor readings, `requiresInspection` components, and `hasFailureMode` failure modes.
4. **Heuristic Evidence Scoring (0–100):**
   - `+35` matching ontology diagnostic code (`indicatesFault`)
   - `+25` matching observed physical symptom signature
   - `+15` linked supporting `Sensor_Reading` (`supportedBy`)
   - `+10` linked `Failure_Mode` (`hasFailureMode`)
   - `-15` if a key reading for the hypothesis is missing
   - *Note:* This is a transparent heuristic score, **not** a statistically calibrated probability.
5. **Multiple Hypotheses & Missing Evidence:** Never declares a single component physically defective without inspection; returns all plausible ranked hypotheses and lists missing physical/telemetry evidence.
