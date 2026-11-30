"""Downstream decision-contamination measurement (ADR-005).

Phase 3's job, per `00_charter/README.md`'s locked definition: a downstream
decision is contaminated by a sensor fault to the degree the decision would
have come out differently had the sensor told the truth. Measuring that
needs two things, both deliberately kept out of Phases 1-2: a downstream
decision that is naive about sensor trust (unlike this engine's own
fault-aware detectors/disambiguator), and a way to compare its output on a
clean vs. faulted version of the same signal.

The decision itself (a trained classifier, `sklearn.linear_model.
LogisticRegression`) lives in the notebook, not here -- `sie_core` holds
only the pure, testable pieces: the feature extractor shared by training
and evaluation, and the clean/faulted comparison. Both are NaN-safe by
construction, since `inject_dropout` produces NaNs and this module must not
crash when a dropout-corrupted channel is the one under test.
"""

from __future__ import annotations

from typing import Literal

import numpy as np

Direction = Literal["unchanged", "false_alarm", "masked"]


def window_features(
    channels: dict[str, np.ndarray], channel_order: list[str], window: int = 20
) -> np.ndarray:
    """Trailing-window [nanmean, nanstd] per channel, in channel_order --
    a 2*len(channel_order)-dim vector. Takes the last `window` samples of
    each channel array, whatever point in time that array ends at (callers
    slice to the sample index they want evaluated before calling this)."""
    feats = []
    for ch in channel_order:
        w = np.asarray(channels[ch], dtype=float)[-window:]
        feats.append(np.nanmean(w))
        feats.append(np.nanstd(w))
    return np.array(feats)


def decision_delta(prob_clean: float, prob_faulted: float, threshold: float = 0.5) -> dict:
    """The charter's own "contaminated decision" definition, applied to a
    probability output: how much and in which direction the decision moved
    between a clean signal and the same signal with a sensor fault injected.

    direction:
    - "unchanged": the binary call (prob >= threshold) didn't flip.
    - "false_alarm": a clean-signal "no fault" call flipped to "fault" once
      the sensor fault was injected -- the sensor lied about a problem that
      isn't there.
    - "masked": a correctly-"fault" call (on an already-faulty base signal)
      flipped back to "no fault" once the sensor fault was injected -- the
      sensor hid a real problem. This is the direction AIP's own
      `sensor_trust="unaudited"` field exists to warn about.
    """
    call_clean = prob_clean >= threshold
    call_faulted = prob_faulted >= threshold
    delta = prob_faulted - prob_clean
    if call_clean == call_faulted:
        direction: Direction = "unchanged"
    elif not call_clean and call_faulted:
        direction = "false_alarm"
    else:
        direction = "masked"
    return {
        "prob_clean": prob_clean,
        "prob_faulted": prob_faulted,
        "delta": delta,
        "call_clean": call_clean,
        "call_faulted": call_faulted,
        "direction": direction,
    }
