# %% [markdown]
# # NB03 — TEP Faulty Ingest: Real Process-Fault Ground Truth
# Downloads `TEP_Faulty_Testing.RData` (real IDV1-20 process faults, verified
# Dataverse file id — see `docs/DATA.md`) and extracts a representative
# subset of real process faults on the same channels NB01 used, as the
# process-fault side of NB04's disambiguation evaluation.
# `TEP_Faulty_Training` is deliberately not used — its fault onset (~sample
# 20) is too early for a trailing baseline window; Testing's onset (~sample
# 160, documented as 8h) comfortably covers it. Conversion target:
# `sie_core/data.py` (already real, not a stub).

# %%
import json
from pathlib import Path

from sie_core.data import FAULTY_TESTING_ONSET, load_faulty_testing

DATA = Path("../data")
CHANNELS = ["xmeas_1", "xmeas_7", "xmeas_9", "xmeas_13", "xmv_3"]  # same
# channels NB01 used, so the instrument-fault and process-fault fixtures
# are directly comparable in NB04.
FAULT_NUMBERS = [1, 4, 8, 13, 19]  # span the documented taxonomy's own
# categories (IDV1 step, IDV4/8 random-variation by different mechanisms,
# IDV13 slow-drift-kinetics, IDV19 undocumented "Unknown") rather than an
# arbitrary run of consecutive numbers.
RUN = 1

# %% [markdown]
# ## 1. Load real data, confirm structure

# %%
faulty = load_faulty_testing()
assert sorted(faulty["fault_number"].unique()) == list(range(1, 21))
run_f1 = faulty[(faulty["fault_number"] == 1) & (faulty["simulation_run"] == RUN)]
assert len(run_f1) == 960, f"expected 960 samples per run, got {len(run_f1)}"
print(f"faulty_testing: {faulty.shape}, {faulty['simulation_run'].nunique()} runs, "
      f"{faulty['fault_number'].nunique()} fault types")

# %% [markdown]
# ## 2. Extract the 5 chosen real process faults

# %%
fixtures = []
for fault_num in FAULT_NUMBERS:
    run = faulty[(faulty["fault_number"] == fault_num) & (faulty["simulation_run"] == RUN)]
    run = run.sort_values("sample")
    fixtures.append({
        "fault_number": fault_num, "onset": FAULTY_TESTING_ONSET,
        "channels": {ch: run[ch].to_numpy().tolist() for ch in CHANNELS},
    })

assert len(fixtures) == len(FAULT_NUMBERS)
print(f"{len(fixtures)} real process-fault fixtures (IDV{FAULT_NUMBERS}), "
      f"{len(CHANNELS)} channels each")

# %% [markdown]
# ## 3. Persist for NB04

# %%
(DATA / "processed").mkdir(parents=True, exist_ok=True)
(DATA / "processed" / "process_fault_fixtures.json").write_text(json.dumps({
    "run": RUN, "onset": FAULTY_TESTING_ONSET, "channels": CHANNELS,
    "fault_numbers": FAULT_NUMBERS, "fixtures": fixtures,
}))
print("NB03 complete.")
