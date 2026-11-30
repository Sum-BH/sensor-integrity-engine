"""Groundedness check for the agent's output (ADR-006), mirroring AIP's
own agent-evaluation module's groundedness check for its work-order agent.

Deliberately minimal: checks that the case's own channel and fault type
actually appear in the narrative, not whether its deeper numeric claims are
accurate (that would need a real LLM response to even have a claim to
check against). On this machine, no LLM endpoint is reachable, so this can
only be verified against narrate()'s rendered-prompt fallback -- which is
grounded tautologically, since the prompt is templated directly from the
evidence. A real model-generated narrative would need an actual reachable
endpoint to test meaningfully; see docs/adr/006-agent-evidence-structure.md.
"""

from __future__ import annotations

from sie_agent.tools import Evidence


def grounded(narrative_text: str, evidence: Evidence) -> bool:
    if evidence.channel and evidence.channel not in narrative_text:
        return False
    return not (evidence.fault_type and evidence.fault_type not in narrative_text)
