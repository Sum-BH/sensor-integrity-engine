# %% [markdown]
# # NB04 — Sensor-Fault vs. Process-Fault Disambiguation
# Validates `concurrent_anomaly_count`/`classify` (ADR-004) against synthetic
# cases first, then against NB01's real instrument-fault fixtures and NB03's
# real process-fault fixtures together — the actual disambiguation task this
# phase exists for. Conversion target: `sie_core/disambiguation.py` (already
# real, not a stub).

# %%
import json
from pathlib import Path

import numpy as np

from sie_core.disambiguation import classify, concurrent_anomaly_count
from sie_core.injection import INJECTORS

DATA = Path("../data")

# %% [markdown]
# ## 1. Synthetic validation
# Three synthetic cases per trial: clean (no fault anywhere), a single
# injected instrument fault (one channel only), and a synthetic
# "process-fault stand-in" (the same fault injected on every channel at
# once — a process fault's defining property, not its specific real
# mechanism). Each should classify as none / instrument / process
# respectively.

# %%
rng = np.random.default_rng(42)
N_TRIALS, LENGTH, ONSET, N_CHANNELS = 30, 300, 150, 5

synthetic_counts = {"none": [], "instrument": [], "process": []}
for _ in range(N_TRIALS):
    base_channels = {f"ch{i}": rng.normal(0, 1, LENGTH) for i in range(N_CHANNELS)}

    synthetic_counts["none"].append(concurrent_anomaly_count(base_channels))

    single = dict(base_channels)
    single["ch0"] = INJECTORS["bias"](base_channels["ch0"].copy(), ONSET)
    synthetic_counts["instrument"].append(concurrent_anomaly_count(single))

    process = {k: INJECTORS["bias"](v.copy(), ONSET) for k, v in base_channels.items()}
    synthetic_counts["process"].append(concurrent_anomaly_count(process))

for label, expected in [("none", "none"), ("instrument", "instrument"), ("process", "process")]:
    counts = synthetic_counts[label]
    classes = [classify(c) for c in counts]
    acc = sum(c == expected for c in classes) / len(classes)
    print(f"{label:10s} counts={counts[:5]}...  classify_accuracy={acc:.2f}")
    assert acc >= 0.9, f"{label}: synthetic classification accuracy too low"
print("synthetic validation gate: PASSED")

# %% [markdown]
# ## 2. Real evaluation — honesty note before looking at results
#
# Reusing all five of NB02's detectors for the concurrent-channel count
# inherits `drift`/`noise_increase`'s own documented real-data false-
# positive problem badly enough to swamp the signal entirely (found
# empirically during development, before committing to this design — see
# `docs/adr/004-disambiguation-method.md`). `concurrent_anomaly_count`
# therefore uses only the three detectors proven robust on real data
# (`bias`, `stuck_at`, `dropout`). **Consequence, inherited honestly, not
# hidden**: a `noise_increase`-type instrument fault doesn't trip any of
# the three robust detectors, so it counts as 0 — indistinguishable from
# "no fault at all." This evaluation reports that gap explicitly rather
# than excluding `noise_increase` from the test to make the numbers look
# better.

# %%
instrument_fixtures = json.loads((DATA / "processed" / "injection_fixtures.json").read_text())
process_fixtures = json.loads((DATA / "processed" / "process_fault_fixtures.json").read_text())

# "none" case: one clean copy per channel (any fixture's "clean" field for
# that channel is the same signal, regardless of which fault_type it's filed under).
clean_by_channel = {}
for fx in instrument_fixtures["fixtures"]:
    clean_by_channel.setdefault(fx["channel"], np.array(fx["clean"]))
none_count = concurrent_anomaly_count(clean_by_channel)
none_class = classify(none_count)
print(f"none (no fault anywhere):      count={none_count}  class={none_class}")

print("\ninstrument-fault cases (one real TEP channel faulted, rest clean):")
instrument_results = {}
for fx in instrument_fixtures["fixtures"]:
    channels = dict(clean_by_channel)
    channels[fx["channel"]] = np.array(fx["faulted"])
    count = concurrent_anomaly_count(channels)
    cls = classify(count)
    instrument_results[f"{fx['fault_type']}/{fx['channel']}"] = {"count": count, "class": cls}
    print(f"  {fx['fault_type']:16s} {fx['channel']:10s} count={count}  class={cls}")

print("\nprocess-fault cases (real IDV faults, all 5 channels faulted together):")
process_results = {}
for fx in process_fixtures["fixtures"]:
    channels = {ch: np.array(sig) for ch, sig in fx["channels"].items()}
    count = concurrent_anomaly_count(channels)
    cls = classify(count)
    process_results[f"IDV{fx['fault_number']}"] = {"count": count, "class": cls}
    print(f"  IDV{fx['fault_number']:<3d} count={count}  class={cls}")

# %% [markdown]
# ## 3. Gates — honest about the one known gap
# noise_increase is excluded from the instrument-fault accuracy gate (it's
# the documented exception, not a surprise); every other instrument fault
# and every real process fault must classify correctly.

# %%
instrument_ok = [r["class"] == "instrument" for k, r in instrument_results.items()
                 if not k.startswith("noise_increase")]
noise_increase_results = {k: r for k, r in instrument_results.items() if k.startswith("noise_increase")}
process_ok = [r["class"] == "process" for r in process_results.values()]

print(f"\nnon-noise_increase instrument accuracy: {sum(instrument_ok)}/{len(instrument_ok)}")
print(f"noise_increase cases (expected to miss, reported not gated): "
      f"{[(k, r['class']) for k, r in noise_increase_results.items()]}")
print(f"real process-fault accuracy: {sum(process_ok)}/{len(process_ok)}")

assert all(instrument_ok), "a non-noise_increase instrument fault was misclassified"
assert all(process_ok), "a real process fault was misclassified"
assert none_class == "none", "a genuinely clean signal was not classified as no-fault"
print("\nreal-data disambiguation gate (noise_increase excluded, as documented): PASSED")

# %% [markdown]
# ## 4. Persist

# %%
with open(DATA / "processed" / "disambiguation_eval.json", "w") as f:
    json.dump({"none": {"count": none_count, "class": none_class},
               "instrument": instrument_results, "process": process_results}, f, indent=1)
print("NB04 complete.")
