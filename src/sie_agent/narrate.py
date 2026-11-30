"""LLM root-cause narration (ADR-006/007): structured Evidence -> plain-
language investigation. Mirrors AIP's own signal-diagnosis module's LLM call --
evidence-grounded prompt discipline, independently implemented.

narrate() never silently substitutes a fallback for a real model response:
its return always names which it got (`source`), so nothing downstream can
mistake a rendered prompt for an actual narrative.
"""

from __future__ import annotations

import json
import logging

import requests

from sie_agent.settings import settings
from sie_agent.tools import Evidence

log = logging.getLogger("sie_agent.narrate")

SYSTEM = (
    "You are a sensor-integrity investigator. Write a short root-cause summary for a "
    "reliability engineer deciding what to do about a flagged instrument. Use ONLY the "
    "evidence provided in the JSON block; do not invent measurements or results. "
    "Structure: (1) what was flagged and on which channel, (2) what the evidence says "
    "(health check, disambiguation, decision-contamination impact), (3) a recommended "
    "action, (4) one explicit sentence stating any known caveat on this finding's "
    "reliability. Maximum 150 words. Plain language."
)


def render_prompt(ev: Evidence) -> str:
    return f"{SYSTEM}\n\nEVIDENCE:\n{json.dumps(ev.model_dump(), indent=2)}\n\nSUMMARY:"


def narrate(
    ev: Evidence, model: str | None = None, dry_run: bool = False, timeout: int = 120
) -> dict:
    """Returns {"text": ..., "source": "llm" | "dry_run" | "fallback"}.

    dry_run=True, or any connection failure against SIE_LLM_BASE_URL, both
    return the rendered prompt itself -- ADR-007's own locked "dry-run /
    rendered-prompt fallback" contract, not two different behaviors.
    """
    prompt = render_prompt(ev)
    if dry_run:
        return {"text": prompt, "source": "dry_run"}
    try:
        resp = requests.post(
            f"{settings.base_url}/chat/completions",
            json={
                "model": model or settings.model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.2,
            },
            headers={"Authorization": f"Bearer {settings.api_key}"} if settings.api_key else {},
            timeout=timeout,
        )
        resp.raise_for_status()
        text = resp.json()["choices"][0]["message"]["content"].strip()
        log.info("narrative generated (%d chars) with %s", len(text), model or settings.model)
        return {"text": text, "source": "llm"}
    except requests.exceptions.RequestException as exc:
        log.warning("LLM endpoint unreachable (%s) -- falling back to rendered prompt", exc)
        return {"text": prompt, "source": "fallback"}
