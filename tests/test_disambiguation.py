"""Unit tests for sie_core.disambiguation against synthetic data -- the
real-TEP evaluation (NB03/NB04) lives in the notebooks, not here, same
split as tests/test_injection_and_health.py."""

import numpy as np
import pytest

from sie_core.disambiguation import classify, concurrent_anomaly_count
from sie_core.injection import INJECTORS

ONSET = 150
LENGTH = 300
N_CHANNELS = 5


@pytest.fixture
def rng():
    return np.random.default_rng(99)


def test_no_fault_classifies_none(rng):
    channels = {f"ch{i}": rng.normal(0, 1, LENGTH) for i in range(N_CHANNELS)}
    assert classify(concurrent_anomaly_count(channels)) == "none"


@pytest.mark.parametrize("name", ["bias", "drift", "stuck_at", "dropout"])
def test_single_channel_fault_classifies_instrument(name, rng):
    """noise_increase is excluded -- it doesn't trip any of the three
    robust detectors concurrent_anomaly_count uses, a documented
    consequence of ADR-003's own finding, not tested as a false failure
    here."""
    channels = {f"ch{i}": rng.normal(0, 1, LENGTH) for i in range(N_CHANNELS)}
    channels["ch0"] = INJECTORS[name](channels["ch0"].copy(), ONSET)
    assert classify(concurrent_anomaly_count(channels)) == "instrument"


def test_multi_channel_fault_classifies_process(rng):
    channels = {f"ch{i}": rng.normal(0, 1, LENGTH) for i in range(N_CHANNELS)}
    channels = {k: INJECTORS["bias"](v.copy(), ONSET) for k, v in channels.items()}
    assert classify(concurrent_anomaly_count(channels)) == "process"


def test_classify_boundaries():
    assert classify(0) == "none"
    assert classify(1) == "instrument"
    assert classify(2) == "process"
    assert classify(5) == "process"
