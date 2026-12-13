# %% [markdown]
# # NB07 — Audit Report: All 30 Real Cases
#
# Phase 5's job: aggregate and render Phases 1-4's own real findings into one readable
# audit report, covering every case actually evaluated so far -- 25 instrument-fault cases
# (`injection_fixtures.json`: 5 channels x 5 fault types) and 5 real process faults
# (`process_fault_fixtures.json`: IDV1/4/8/13/19). No new measurement happens here;
# this only runs the existing `sie_agent.graph.build_graph()` across the full case list
# and renders the result. Conversion target: `sie_agent.report` (already real, not a stub).

# %%
import json
from pathlib import Path

from sie_agent.graph import build_graph
from sie_agent.narrate import narrate
from sie_agent.report import generate_audit_report
from sie_agent.tools import Evidence

DATA = Path("../data/processed")
REPORT_DIR = Path(".")

# %% [markdown]
# ## 1. Confirm the eval files this notebook depends on actually exist

# %%
for filename in ("health_check_eval.json", "disambiguation_eval.json", "contamination_eval.json"):
    path = DATA / filename
    assert path.exists(), f"{filename} missing -- run NB02/NB04/NB05 first"
print("all three Phase 1-3 eval files present")

# %% [markdown]
# ## 2. Attempt one real LLM call -- establish the narrative source at this run time
#
# Not assumed from any earlier run's finding; checked again here, once, and the bulk
# 30-case generation below follows whatever this probe finds. A reachable endpoint means
# real model narratives; an unreachable one means the rendered prompt, labelled as such
# in the report itself. The notebook does not force either outcome.

# %%
# The probe's timeout must tolerate a *cold model load*, not just a TCP connect. A 5s
# probe here previously reported "unreachable" against a perfectly healthy endpoint
# whose model had simply been evicted from VRAM between runs, and the whole 30-case
# bulk run silently fell back because of it (plan.md §14). The probe exists to answer
# "can this run actually get a completion?", and on a cold model that legitimately
# takes tens of seconds.
probe = narrate(Evidence(channel="probe", fault_type="bias"), dry_run=False, timeout=180)
live_llm_reachable_now = probe["source"] == "llm"
print(f"live LLM reachable this run: {live_llm_reachable_now}")
print(
    "bulk run below will use the live model"
    if live_llm_reachable_now
    else "unreachable -- bulk run below falls back to the rendered prompt, "
    "stated in the report itself"
)

# %% [markdown]
# ## 3. Build the full 30-case list

# %%
INSTRUMENT_CHANNELS = ["xmeas_1", "xmeas_7", "xmeas_9", "xmeas_13", "xmv_3"]
INSTRUMENT_FAULT_TYPES = ["bias", "drift", "stuck_at", "dropout", "noise_increase"]
PROCESS_FAULT_NUMBERS = [1, 4, 8, 13, 19]

cases = [
    {"channel": ch, "fault_type": ft} for ft in INSTRUMENT_FAULT_TYPES for ch in INSTRUMENT_CHANNELS
] + [{"fault_number": n} for n in PROCESS_FAULT_NUMBERS]
assert len(cases) == 30
print(f"{len(cases)} cases built: 25 instrument + 5 real process fault")

# %% [markdown]
# ## 4. Generate the report

# %%
graph = build_graph()
report_md, results = generate_audit_report(
    cases, graph=graph, dry_run=not live_llm_reachable_now
)
print(f"report generated: {len(report_md)} chars, {len(results)} case results")

# %% [markdown]
# ## 5. Gate -- aggregate caveat counts must match what Phases 1-3 already measured
#
# Not "did it run" -- these three numbers are independently derivable from documents
# already written (`docs/adr/003/004/005`), so a mismatch here means a real bug in the
# aggregation, not something to adjust the gate around.

# %%
known_limitation = sum(
    1 for r in results if any("known real-data limitation" in c for c in r["evidence"]["caveats"])
)
disambiguation_mismatch = sum(
    1 for r in results if any("classified this case as" in c for c in r["evidence"]["caveats"])
)
masking = sum(1 for r in results if any("masked a real" in c for c in r["evidence"]["caveats"]))

print(
    f"known-limitation caveat: {known_limitation}/30 (expected 10: drift+noise_increase x 5 channels)"
)
print(
    f"disambiguation-mismatch caveat: {disambiguation_mismatch}/30 (expected 3: ADR-004's noise_increase gap)"
)
print(f"masking caveat: {masking}/30 (expected 10: stuck_at+dropout x 5 channels each)")

assert known_limitation == 10, "known-limitation caveat count doesn't match health_check_eval.json"
assert disambiguation_mismatch == 3, (
    "disambiguation-mismatch caveat count doesn't match ADR-004's finding"
)
assert masking == 10, "masking caveat count doesn't match ADR-005's finding"
print("\nNB07 gate (aggregate caveat counts match Phases 1-3's own measured findings): PASSED")

# %% [markdown]
# ## 6. Persist -- the report is committed (tracked), the raw results are not (gitignored)

# %%
(REPORT_DIR / "sample_audit_report.md").write_text(report_md)
(DATA / "audit_report_cases.json").write_text(json.dumps({"results": results}, default=str))
print(
    "NB07 complete. Wrote 05_reporting/sample_audit_report.md and "
    "data/processed/audit_report_cases.json"
)
