# %% [markdown]
# # NB01 — TEP Ingest + Synthetic Instrument-Fault Injection
# Downloads the two FaultFree TEP files (verified Dataverse file ids — see
# `docs/DATA.md`), picks one real simulation run and five representative
# process variables, and injects each of the five fault types from
# `docs/adr/003-instrument-fault-taxonomy.md` at a fixed onset. Writes the
# labelled (clean, faulted, fault_type, onset) fixtures NB02 evaluates
# against. Conversion target: `sie_core/data.py` + `sie_core/injection.py`
# (both already real modules, not stubs — this notebook exercises them).

# %%
import json
from pathlib import Path

import numpy as np

from sie_core.data import load_fault_free
from sie_core.injection import INJECTORS

DATA = Path("../data")
ONSET = 250  # halfway through each 500-sample run -- 250 clean samples for
# baseline, 250 post-onset samples for detection, comfortably larger than
# any detector's own baseline/window needs (max: drift's 50+100=150).
CHANNELS = ["xmeas_1", "xmeas_7", "xmeas_9", "xmeas_13", "xmv_3"]  # span both
# measured (XMEAS) and manipulated (XMV) variable groups, and a range of
# natural scales (xmeas_9 std~0.02 vs xmeas_7 std~6 in run 1) -- deliberately
# not cherry-picked for "nice" behavior, see NB02's honesty note on this.

# %% [markdown]
# ## 1. Load real data, select one run

# %%
train = load_fault_free("training")
run = train[train["simulation_run"] == 1].sort_values("sample")
assert len(run) == 500, f"expected 500 samples in one TEP run, got {len(run)}"
assert (run["fault_number"] == 0).all(), "FaultFree data must have no native process fault"
print(f"run 1: {len(run)} samples, {len(CHANNELS)} channels selected")

# %% [markdown]
# ## 2. Inject all 5 fault types on all 5 channels

# %%
rng = np.random.default_rng(42)
fixtures = []
for ch in CHANNELS:
    clean = run[ch].to_numpy()
    for fault_name, inject in INJECTORS.items():
        kwargs = {"rng": rng} if fault_name == "noise_increase" else {}
        faulted = inject(clean.copy(), ONSET, **kwargs)
        fixtures.append({
            "channel": ch, "fault_type": fault_name, "onset": ONSET,
            "clean": clean.tolist(), "faulted": faulted.tolist(),
        })

assert len(fixtures) == len(CHANNELS) * len(INJECTORS)
print(f"{len(fixtures)} injected fixtures ({len(CHANNELS)} channels x {len(INJECTORS)} fault types)")

# %% [markdown]
# ## 3. Persist for NB02

# %%
(DATA / "processed").mkdir(parents=True, exist_ok=True)
(DATA / "processed" / "injection_fixtures.json").write_text(json.dumps({
    "run": 1, "onset": ONSET, "channels": CHANNELS,
    "fault_types": list(INJECTORS), "fixtures": fixtures,
}))
print("NB01 complete.")
