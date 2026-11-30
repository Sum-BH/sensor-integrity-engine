"""Sensor-fault vs. process-fault disambiguation (ADR-004).

Hypothesis: a synthetic instrument fault (sie_core.injection) is injected
onto exactly one channel in isolation, so only that channel's own
statistics should move. A real process fault (TEP's IDV1-20) perturbs the
physical process itself, so multiple physically coupled channels should
show a concurrent deviation together. Concurrent-anomaly-count across
channels tests exactly that.

**Uses only the three detectors proven robust on real data**
(sie_core.health: bias, stuck_at, dropout), not all five. Found
empirically, before committing to this design: counting with all five
detectors inherits drift/noise_increase's own documented real-data
false-positive problem (ADR-003) badly enough that it swamps the signal
entirely -- a genuinely clean FaultFree run and a single-channel bias
injection both counted 4/5 channels "anomalous," indistinguishable. The
three robust detectors alone gave a clean separation instead: 0 for a
truly clean run, 1 for a single injected instrument fault, 3-4 for a
real multi-channel process fault (verified against real TEP data for
IDV1/4/8/13/19, not assumed).

**Known gap, inherited honestly, not hidden**: noise_increase-type
instrument faults aren't disambiguable by this method -- they don't trip
any of the three robust detectors, so they count as 0, indistinguishable
from "no fault at all." This is a direct consequence of noise_increase
already being the least real-data-robust detector (ADR-003), not a new,
separate problem this module introduces.
"""

from __future__ import annotations

from typing import Literal

import numpy as np

from sie_core.health import DETECTORS

ROBUST_DETECTORS = ("bias", "stuck_at", "dropout")

Classification = Literal["none", "instrument", "process"]


def concurrent_anomaly_count(channel_signals: dict[str, np.ndarray]) -> int:
    """Number of distinct channels where at least one robust detector
    fires. channel_signals: {channel_name: signal_array}."""
    count = 0
    for signal in channel_signals.values():
        if any(DETECTORS[name](signal) is not None for name in ROBUST_DETECTORS):
            count += 1
    return count


def classify(count: int, process_threshold: int = 2) -> Classification:
    """count==0 -> no fault; count==1 -> instrument-fault signature
    (isolated to one channel); count>=process_threshold -> process-fault
    signature (multiple physically coupled channels moved together).
    process_threshold=2 is the default because the real data this was
    validated against showed a clean gap (instrument: always 1; real
    process faults: 3-4) -- not tuned to split a narrow margin."""
    if count == 0:
        return "none"
    if count < process_threshold:
        return "instrument"
    return "process"
