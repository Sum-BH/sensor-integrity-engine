"""Synthetic instrument-fault injection on clean TEP signals.

See docs/adr/003-instrument-fault-taxonomy.md for why these five fault
types, and why cross-talk is deliberately excluded (deferred to
02_disambiguation -- it's a multi-sensor question, not a single-sensor
health check). Every injector takes a clean 1-D signal (one sensor's
trajectory across samples) and an onset index, and returns a *new*
faulted array -- the clean signal is never mutated in place, since
evaluation needs both the clean and faulted versions side by side.
"""

from __future__ import annotations

import numpy as np


def _baseline_std(signal: np.ndarray, onset: int) -> float:
    pre = signal[:onset] if onset > 1 else signal
    return float(np.std(pre)) + 1e-9


def inject_bias(signal: np.ndarray, onset: int, k: float = 5.0) -> np.ndarray:
    """Constant additive offset of k * baseline_std from onset onward.
    k=5.0 (not a more "textbook" 3.0) because real TEP process channels
    need z_thresh=4.0 to avoid false-positiving on their own natural
    variation (see sie_core.health.detect_bias) -- a 3-sigma injected
    bias wouldn't clear that threshold with real margin; 5-sigma does."""
    out = signal.copy()
    out[onset:] += k * _baseline_std(signal, onset)
    return out


def inject_drift(signal: np.ndarray, onset: int, rate: float = 0.05) -> np.ndarray:
    """Linearly growing offset from onset -- rate is in baseline_std per
    sample, distinct from inject_bias's instantaneous step."""
    out = signal.copy()
    n = len(signal) - onset
    ramp = rate * _baseline_std(signal, onset) * np.arange(n)
    out[onset:] += ramp
    return out


def inject_stuck_at(signal: np.ndarray, onset: int) -> np.ndarray:
    """Value freezes to its value-at-onset for the rest of the signal."""
    out = signal.copy()
    out[onset:] = signal[onset]
    return out


def inject_dropout(signal: np.ndarray, onset: int, span: int = 20) -> np.ndarray:
    """A contiguous span of samples marked missing (NaN)."""
    out = signal.copy().astype(float)
    end = min(onset + span, len(signal))
    out[onset:end] = np.nan
    return out


def inject_noise_increase(
    signal: np.ndarray, onset: int, factor: float = 4.0, rng: np.random.Generator | None = None
) -> np.ndarray:
    """Added Gaussian noise such that variance from onset onward is
    ~factor times the pre-onset baseline variance."""
    rng = rng or np.random.default_rng()
    base_std = _baseline_std(signal, onset)
    out = signal.copy()
    n = len(signal) - onset
    extra_std = base_std * (factor - 1) ** 0.5
    out[onset:] += rng.normal(0, extra_std, n)
    return out


INJECTORS = {
    "bias": inject_bias,
    "drift": inject_drift,
    "stuck_at": inject_stuck_at,
    "dropout": inject_dropout,
    "noise_increase": inject_noise_increase,
}
