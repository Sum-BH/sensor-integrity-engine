"""Unit tests for sie_core.decision against synthetic data -- classifier
training and the real-TEP contamination evaluation (NB05) live in the
notebook, not here, same split as every other core module in this repo."""

import numpy as np
import pytest

from sie_core.decision import decision_delta, window_features


@pytest.fixture
def rng():
    return np.random.default_rng(7)


def test_window_features_shape_and_order(rng):
    channels = {"a": rng.normal(10, 1, 100), "b": rng.normal(-5, 2, 100)}
    feats = window_features(channels, channel_order=["a", "b"], window=20)
    assert feats.shape == (4,)
    assert feats[0] == pytest.approx(np.mean(channels["a"][-20:]))
    assert feats[1] == pytest.approx(np.std(channels["a"][-20:]))
    assert feats[2] == pytest.approx(np.mean(channels["b"][-20:]))
    assert feats[3] == pytest.approx(np.std(channels["b"][-20:]))


def test_window_features_nan_safe(rng):
    """A dropout-corrupted channel (NaNs in the trailing window) must still
    produce a finite feature, not crash or return NaN -- as long as the
    window isn't entirely NaN."""
    signal = rng.normal(0, 1, 50)
    signal[-20:-15] = np.nan
    channels = {"a": signal}
    feats = window_features(channels, channel_order=["a"], window=20)
    assert np.all(np.isfinite(feats))


def test_decision_delta_unchanged_below_threshold():
    result = decision_delta(prob_clean=0.1, prob_faulted=0.2, threshold=0.5)
    assert result["direction"] == "unchanged"
    assert result["call_clean"] is False
    assert result["call_faulted"] is False
    assert result["delta"] == pytest.approx(0.1)


def test_decision_delta_unchanged_above_threshold():
    result = decision_delta(prob_clean=0.8, prob_faulted=0.9, threshold=0.5)
    assert result["direction"] == "unchanged"
    assert result["call_clean"] is True
    assert result["call_faulted"] is True


def test_decision_delta_false_alarm():
    result = decision_delta(prob_clean=0.2, prob_faulted=0.7, threshold=0.5)
    assert result["direction"] == "false_alarm"
    assert result["call_clean"] is False
    assert result["call_faulted"] is True


def test_decision_delta_masked():
    result = decision_delta(prob_clean=0.9, prob_faulted=0.3, threshold=0.5)
    assert result["direction"] == "masked"
    assert result["call_clean"] is True
    assert result["call_faulted"] is False
