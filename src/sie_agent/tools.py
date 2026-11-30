"""Evidence gathering for the investigation agent (ADR-006).

Reads Phases 1-3's own real evaluation outputs from data/processed/ --
never recomputes them, never invents a number not already measured.
Degrades gracefully (None fields, not a crash) when an eval file doesn't
exist yet, mirroring AIP's own agent-tools module's signal-query precedent.

Caveats are derived live from the eval JSONs themselves, not a hand-
maintained table -- see gather_evidence's docstring for exactly which
field each caveat comes from. This keeps docs/LIMITATIONS.md the single
source of truth; this module only reads what's already there.
"""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel

from sie_core.paths import paths

_HEALTH_FILE = "health_check_eval.json"
_DISAMBIGUATION_FILE = "disambiguation_eval.json"
_CONTAMINATION_FILE = "contamination_eval.json"


class Evidence(BaseModel):
    channel: str | None = None
    fault_type: str | None = None
    fault_number: int | None = None
    health_check: dict | None = None
    disambiguation: dict | None = None
    contamination: dict | None = None
    caveats: list[str] = []


def _load(data_dir: Path, filename: str) -> dict | None:
    path = data_dir / filename
    return json.loads(path.read_text()) if path.exists() else None


def _masking_rate(masking: dict, fault_type: str) -> tuple[int, int]:
    """(masked_count, total_count) across every real-fault/channel
    combination for this fault_type, from contamination_eval.json's own
    `masking` dict -- keys are "IDV{n}/{fault_type}/{channel}"."""
    cases = [v for k, v in masking.items() if k.split("/")[1] == fault_type]
    masked = sum(1 for v in cases if v["direction"] == "masked")
    return masked, len(cases)


def gather_evidence(
    channel: str | None = None,
    fault_type: str | None = None,
    fault_number: int | None = None,
    data_dir: str | Path | None = None,
) -> Evidence:
    """Assembles the three Phase 1-3 verdicts for one case, plus caveats
    derived live from those same files:

    - "known limitation" caveat: fault_type appears in health_check_eval's
      own `known_limitation_detectors` list (Phase 1's real-data finding).
    - "disambiguation mismatch" caveat: the disambiguation verdict's class
      doesn't match the case's own expected label (instrument when a
      channel+fault_type case, process when a fault_number case) -- the
      direct, general form of noise_increase's known gap (ADR-004), not
      hardcoded to that one fault type.
    - "masking" caveat: fault_type's measured masking rate across
      contamination_eval's real cases (ADR-005) is above zero.
    """
    data_dir = Path(data_dir) if data_dir else paths.processed
    health = _load(data_dir, _HEALTH_FILE)
    disambiguation = _load(data_dir, _DISAMBIGUATION_FILE)
    contamination = _load(data_dir, _CONTAMINATION_FILE)

    caveats: list[str] = []

    health_check = None
    if health and fault_type:
        health_check = health.get("real_tep", {}).get(fault_type)
        if fault_type in health.get("known_limitation_detectors", []):
            caveats.append(
                f"'{fault_type}' is a known real-data limitation detector (ADR-003): "
                "it can false-positive on real channels' own natural variation, not "
                "only on an actual injected fault."
            )

    disambiguation_result = None
    expected_class = None
    if disambiguation:
        if fault_type and channel:
            key = f"{fault_type}/{channel}"
            disambiguation_result = disambiguation.get("instrument", {}).get(key)
            expected_class = "instrument"
        elif fault_number is not None:
            key = f"IDV{fault_number}"
            disambiguation_result = disambiguation.get("process", {}).get(key)
            expected_class = "process"
        if disambiguation_result and expected_class:
            actual_class = disambiguation_result.get("class")
            if actual_class != expected_class:
                caveats.append(
                    f"Disambiguation (ADR-004) classified this case as '{actual_class}', "
                    f"not the expected '{expected_class}' -- this fault type may be "
                    "invisible to that method."
                )

    contamination_result = None
    if contamination and fault_type and channel:
        contamination_result = contamination.get("false_alarm", {}).get(f"{fault_type}/{channel}")
    if contamination and fault_type:
        masking = contamination.get("masking", {})
        masked, total = _masking_rate(masking, fault_type)
        if total and masked > 0:
            caveats.append(
                f"'{fault_type}' masked a real, already-occurring process fault from the "
                f"decision-contamination classifier in {masked}/{total} measured cases "
                "(ADR-005) -- it can hide a real problem, not just cause a false alarm."
            )

    return Evidence(
        channel=channel,
        fault_type=fault_type,
        fault_number=fault_number,
        health_check=health_check,
        disambiguation=disambiguation_result,
        contamination=contamination_result,
        caveats=caveats,
    )
