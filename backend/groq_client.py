from __future__ import annotations

import json
import os
from typing import Any

from dotenv import load_dotenv
from groq import Groq

load_dotenv()


def _deterministic_fallback(investigation: dict[str, Any]) -> str:
    ev = investigation.get("available_sensor_evidence", {})
    hyps = investigation.get("ranked_fault_hypotheses", [])
    missing = investigation.get("missing_evidence", [])
    inspections = investigation.get("recommended_inspections", [])

    if investigation.get("insufficient_evidence") or not hyps:
        return (
            "### Diagnostic Summary (Deterministic Engine)\n"
            f"- **Detected Event:** {investigation.get('detected_event')}\n"
            "- **Status:** Insufficient diagnostic evidence to isolate a component fault.\n"
            f"- **Missing Evidence:** {', '.join(missing[:3])}\n"
            "- **Next Step:** Collect missing sensor readings and perform physical inspection before concluding."
        )

    top_lines = "\n".join(
        f"- **{h['hypothesis_id']}** (Score: {h['evidence_score']}/100, {h['uncertainty_level']}): "
        f"Suspects {', '.join(h['candidate_components'])}. {h['reason']}"
        for h in hyps[:4]
    )
    insp_lines = "\n".join(
        f"- **{r['component']}**: {r['recommended_inspection']}"
        for r in inspections[:5]
    )
    return (
        "### Diagnostic Engineering Explanation\n"
        f"**What Happened:** {investigation.get('detected_event')} (synthetic scenario `{ev.get('diagnostic_codes')}`).\n\n"
        f"**Observed Evidence:** Speed={ev.get('vehicle_speed_kmh')} km/h, "
        f"Pedal={ev.get('pedal_position_pct')}%, "
        f"Pressure={ev.get('actual_brake_pressure_bar')} bar (expected {ev.get('expected_brake_pressure_bar')} bar).\n\n"
        f"**Suspected Hypotheses (Not Confirmed):**\n{top_lines}\n\n"
        f"**Missing Evidence:** {'; '.join(missing[:3])}\n\n"
        f"**Recommended Next Inspections:**\n{insp_lines}\n\n"
        "> *Safety Notice:* Read-only synthetic prototype. Stop safely if real brake loss occurs."
    )


def generate_ai_explanation(investigation: dict[str, Any]) -> dict[str, Any]:
    """Generate a grounded engineering explanation from structured diagnostic output only."""
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    model = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b").strip()

    if not api_key:
        return {
            "provider": "deterministic-fallback",
            "model": "none",
            "explanation": _deterministic_fallback(investigation),
        }

    system_prompt = (
        "You are an Automotive Diagnostic Systems Engineer explaining results from AutoTrace AI. "
        "CRITICAL RULES:\n"
        "1. Use ONLY the structured JSON diagnostic results provided. NEVER invent sensor values, "
        "component relationships, or diagnostic codes.\n"
        "2. If insufficient_evidence is true or ranked_fault_hypotheses is empty, explicitly state "
        "that there is not enough evidence.\n"
        "3. Never claim a component is physically defective without inspection; clearly distinguish "
        "hypotheses from confirmed failures.\n"
        "4. Answer clearly: What happened, What evidence was observed, Which components are suspected "
        "and why, What evidence is missing, and What an engineer should inspect next."
    )

    compact_payload = {
        "detected_event": investigation.get("detected_event"),
        "insufficient_evidence": investigation.get("insufficient_evidence"),
        "vehicle_condition": investigation.get("vehicle_condition"),
        "available_sensor_evidence": investigation.get("available_sensor_evidence"),
        "ranked_fault_hypotheses": [
            {
                "hypothesis_id": h["hypothesis_id"],
                "candidate_components": h["candidate_components"],
                "associated_failure_modes": h["associated_failure_modes"],
                "supporting_diagnostic_codes": h["supporting_diagnostic_codes"],
                "evidence_score": h["evidence_score"],
                "uncertainty_level": h["uncertainty_level"],
                "reason": h["reason"],
            }
            for h in investigation.get("ranked_fault_hypotheses", [])
        ],
        "missing_evidence": investigation.get("missing_evidence"),
        "recommended_inspections": investigation.get("recommended_inspections"),
        "safety_notice": investigation.get("safety_notice"),
    }

    try:
        client = Groq(api_key=api_key)
        resp = client.chat.completions.create(
            model=model,
            temperature=0.1,
            max_tokens=700,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": json.dumps(compact_payload, indent=2)},
            ],
        )
        text = resp.choices[0].message.content or _deterministic_fallback(investigation)
        return {
            "provider": "groq",
            "model": model,
            "explanation": text,
        }
    except Exception:
        return {
            "provider": "deterministic-fallback",
            "model": "none",
            "explanation": _deterministic_fallback(investigation),
        }
