# %% [markdown]
# # NB02 — Instrument Health Checks: Validation + Real-Data Evaluation
# Two distinct evaluations, kept separate on purpose:
#
# 1. **Synthetic iid validation** — proves each detector's statistical
#    method is sound when its own assumptions hold (clean Gaussian noise).
#    Gated: false-positive rate and detection rate both asserted.
# 2. **Real TEP evaluation** — runs the same detectors against NB01's real
#    process-variable fixtures. **Not uniformly gated** — see the honesty
#    note before the real-data section for why. Conversion target:
#    `sie_core/health.py` (already real, not a stub).

# %%
import json
from pathlib import Path

import numpy as np

from sie_core.health import DETECTORS
from sie_core.injection import INJECTORS

DATA = Path("../data")

# %% [markdown]
# ## 1. Synthetic iid validation (the thresholds' home turf)
# These defaults were tuned empirically against exactly this kind of
# signal (`sie_core/health.py`'s own docstrings record the tuning: e.g.
# bias's original 4.0 z-threshold never actually caught a 3-sigma
# injected bias; drift's original 30-sample window gave 55% false
# positives before widening to 100). This section re-proves those
# numbers for real, not from memory.

# %%
rng = np.random.default_rng(42)
N_TRIALS, LENGTH, ONSET = 50, 300, 150

synthetic_results = {}
for name in INJECTORS:
    hits = fps = 0
    for _ in range(N_TRIALS):
        clean = rng.normal(0, 1, LENGTH)
        kwargs = {"rng": rng} if name == "noise_increase" else {}
        faulted = INJECTORS[name](clean.copy(), ONSET, **kwargs)
        if DETECTORS[name](faulted) is not None:
            hits += 1
        if DETECTORS[name](clean.copy()) is not None:
            fps += 1
    synthetic_results[name] = {"detect_rate": hits / N_TRIALS, "fp_rate": fps / N_TRIALS}
    print(f"{name:16s} detect_rate={hits}/{N_TRIALS}  fp_rate={fps}/{N_TRIALS}")

for name, r in synthetic_results.items():
    assert r["detect_rate"] >= 0.9, f"{name}: detection rate too low on synthetic data"
    assert r["fp_rate"] <= 0.1, f"{name}: false-positive rate too high on synthetic data"
print("synthetic validation gate: PASSED")

# %% [markdown]
# ## 2. Real TEP evaluation — honesty note before looking at results
#
# TEP's own "fault-free" process variables are **not stationary/iid** —
# they carry real control-loop dynamics (setpoint tracking, startup
# transients) even with zero injected or native fault. This was found by
# actually running the detectors against real channels, not assumed:
# `bias`, `stuck_at`, and `dropout` generalize cleanly (they test for an
# instantaneous/absolute change, which real process drift doesn't
# resemble). `drift` and `noise_increase` compare a window against a
# *fixed* early-run baseline, and real process variables can legitimately
# move enough over 500 samples to trip that comparison without any fault
# at all — tried a sliding-baseline variant and a per-channel self-
# calibrated threshold during development; both still false-positived on
# some real channels, because the non-stationarity is in the process
# itself, not an artifact of one particular threshold choice. **This is
# reported, not hidden or gated around; see `docs/LIMITATIONS.md`.**

# %%
fixtures = json.loads((DATA / "processed" / "injection_fixtures.json").read_text())
ROBUST = {"bias", "stuck_at", "dropout"}  # 0% FP on real channels, every time
NEEDS_WORK = {"drift", "noise_increase"}  # real-channel FP rate reported, not gated

real_detect, real_fp = {n: [] for n in INJECTORS}, {n: [] for n in INJECTORS}
for fx in fixtures["fixtures"]:
    name = fx["fault_type"]
    clean = np.array(fx["clean"])
    faulted = np.array(fx["faulted"])
    real_detect[name].append(DETECTORS[name](faulted) is not None)
    real_fp[name].append(DETECTORS[name](clean) is not None)

print(f"\nreal TEP evaluation (run 1, {len(fixtures['channels'])} channels):")
real_results = {}
for name in INJECTORS:
    d, f = real_detect[name], real_fp[name]
    rate_d, rate_f = sum(d) / len(d), sum(f) / len(f)
    real_results[name] = {"detect_rate": rate_d, "fp_rate": rate_f, "n": len(d)}
    tag = "ROBUST" if name in ROBUST else "KNOWN LIMITATION"
    print(f"  {name:16s} detect_rate={sum(d)}/{len(d)}  fp_rate={sum(f)}/{len(f)}  [{tag}]")

for name in ROBUST:
    assert real_results[name]["fp_rate"] == 0.0, f"{name} was robust in dev -- real-data FP regressed"
    assert real_results[name]["detect_rate"] == 1.0, f"{name} was 100% in dev -- real-data detection regressed"
for name in NEEDS_WORK:
    # No FP gate here -- see the honesty note above. Detection rate (not
    # FP rate) still must hold: an injected fault this large must still
    # be found, even on a channel whose natural variation also trips it.
    assert real_results[name]["detect_rate"] == 1.0, f"{name}: even detection regressed, not just FP"
print("\nreal-data gate (robust detectors only; drift/noise_increase reported, not gated): PASSED")

# %% [markdown]
# ## 3. Persist

# %%
with open(DATA / "processed" / "health_check_eval.json", "w") as f:
    json.dump({"synthetic": synthetic_results, "real_tep": real_results,
               "robust_detectors": sorted(ROBUST),
               "known_limitation_detectors": sorted(NEEDS_WORK)}, f, indent=1)
print("NB02 complete.")
