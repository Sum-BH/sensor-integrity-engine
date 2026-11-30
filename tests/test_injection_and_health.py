"""Unit tests for sie_core.injection / sie_core.health against synthetic
iid data -- the real-TEP evaluation lives in NB02, not here, since it
needs the downloaded dataset and is intentionally a notebook-level
honesty exercise (see docs/LIMITATIONS.md), not a pytest gate."""

import numpy as np
import pytest

from sie_core.health import DETECTORS
from sie_core.injection import INJECTORS

ONSET = 150
LENGTH = 300


@pytest.fixture
def rng():
    return np.random.default_rng(123)


@pytest.mark.parametrize("name", list(INJECTORS))
def test_detects_its_own_injected_fault(name, rng):
    clean = rng.normal(0, 1, LENGTH)
    kwargs = {"rng": rng} if name == "noise_increase" else {}
    faulted = INJECTORS[name](clean.copy(), ONSET, **kwargs)
    assert DETECTORS[name](faulted) is not None


@pytest.mark.parametrize("name", list(DETECTORS))
def test_no_false_positive_on_clean_signal(name, rng):
    clean = rng.normal(0, 1, LENGTH)
    assert DETECTORS[name](clean) is None


def test_fault_free_before_onset_detectors_see_clean_prefix(rng):
    """Every injector must leave the pre-onset region untouched -- the
    detectors' baseline window depends on this."""
    clean = rng.normal(0, 1, LENGTH)
    for name, inject in INJECTORS.items():
        kwargs = {"rng": rng} if name == "noise_increase" else {}
        faulted = inject(clean.copy(), ONSET, **kwargs)
        np.testing.assert_array_equal(faulted[:ONSET], clean[:ONSET])


def test_detection_rate_across_trials(rng):
    """Aggregate check: >=90% detection, <=10% false-positive rate across
    50 independent trials per fault type -- the same gate NB02 asserts,
    kept here too so `make test` alone catches a regression."""
    n_trials = 50
    for name in INJECTORS:
        hits = fps = 0
        for _ in range(n_trials):
            clean = rng.normal(0, 1, LENGTH)
            kwargs = {"rng": rng} if name == "noise_increase" else {}
            faulted = INJECTORS[name](clean.copy(), ONSET, **kwargs)
            hits += DETECTORS[name](faulted) is not None
            fps += DETECTORS[name](clean.copy()) is not None
        assert hits / n_trials >= 0.9, f"{name}: detection rate below gate"
        assert fps / n_trials <= 0.1, f"{name}: false-positive rate above gate"
