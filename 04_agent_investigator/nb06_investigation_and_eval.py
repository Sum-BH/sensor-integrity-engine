# %% [markdown]
# # NB06 — Investigation Agent: Three Real Cases
#
# Runs the LangGraph investigation agent (`sie_agent.graph.build_graph`) against three
# real cases spanning this engine's own findings so far: one robust instrument case
# (`bias`/`xmeas_13`), one known-limitation case (`noise_increase`/`xmeas_9`), and one real
# process fault (`IDV1`). Attempts a real LLM call first, so "no live endpoint reachable"
# is verified at this run time, not assumed from an earlier one-off check. Gated on the
# evidence `gather_evidence` assembles matching the underlying eval JSONs exactly, and on
# groundedness; whether a live narrative was obtained is reported, not gated. Conversion
# target: `sie_agent` (already real, not a stub).

# %%
import json
from pathlib import Path

from sie_agent.evaluation import grounded
from sie_agent.graph import build_graph
from sie_agent.tools import Evidence

DATA = Path("../data/processed")
CASES = [
    {"channel": "xmeas_13", "fault_type": "bias"},
    {"channel": "xmeas_9", "fault_type": "noise_increase"},
    {"fault_number": 1},
]

# %% [markdown]
# ## 1. Confirm the eval files this notebook depends on actually exist
#
# NB02/NB04/NB05 must have been run first -- this phase adds no new data, it only reads
# what Phases 1-3 already measured.

# %%
for filename in ("health_check_eval.json", "disambiguation_eval.json", "contamination_eval.json"):
    path = DATA / filename
    assert path.exists(), f"{filename} missing -- run NB02/NB04/NB05 first"
print("all three Phase 1-3 eval files present")

# %% [markdown]
# ## 2. Run the graph on each case

# %%
graph = build_graph()
results = []
for case in CASES:
    cfg = {"configurable": {"thread_id": f"nb06-{case}"}}
    out = graph.invoke({**case, "dry_run": False}, cfg)
    results.append({"case": case, "evidence": out["evidence"], "narrative": out["narrative"]})
    label = case.get("fault_type") or f"IDV{case.get('fault_number')}"
    print(
        f"\n{label} ({case.get('channel', 'process fault')}): "
        f"narrative source = {out['narrative']['source']}"
    )
    print(f"  caveats: {out['evidence']['caveats'] or '(none)'}")

# %% [markdown]
# ## 3. Honesty note on narrative source, before looking at the gate
#
# Whether a local LLM endpoint is reachable is a per-machine fact, re-checked on every
# run by attempting a real call rather than assumed either way. `source` is `"llm"` when
# one answered and `"fallback"` when none did -- in which case the "narrative" is the
# rendered prompt itself, not a model-generated summary. Either way it is reported
# explicitly below, never disguised as the other.

# %%
sources = {
    r["case"].get("fault_type", f"IDV{r['case'].get('fault_number')}"): r["narrative"]["source"]
    for r in results
}
print(f"narrative sources: {sources}")
live_llm_reachable = any(s == "llm" for s in sources.values())
print(f"live LLM reachable this run: {live_llm_reachable}")

# %% [markdown]
# ## 4. Gate -- evidence correctness and groundedness, not narrative content
#
# A real LLM response's content can't be gated on -- it is non-deterministic, so asserting
# on its wording would make the gate flaky without making it stronger. What's gated:
# `gather_evidence` pulled the right real numbers out of Phase 1-3's own eval files, and
# whatever narrative came back (model-generated or fallback) is grounded in the case it
# was given. That gate is the same either way, which is the point.

# %%
health_eval = json.loads((DATA / "health_check_eval.json").read_text())
disambiguation_eval = json.loads((DATA / "disambiguation_eval.json").read_text())

checks = []
for r in results:
    case, ev = r["case"], Evidence(**r["evidence"])
    if case.get("fault_type"):
        expected_health = health_eval.get("real_tep", {}).get(case["fault_type"])
        checks.append(ev.health_check == expected_health)
    if case.get("channel") and case.get("fault_type"):
        key = f"{case['fault_type']}/{case['channel']}"
        expected_disambig = disambiguation_eval.get("instrument", {}).get(key)
        checks.append(ev.disambiguation == expected_disambig)
    elif case.get("fault_number") is not None:
        key = f"IDV{case['fault_number']}"
        expected_disambig = disambiguation_eval.get("process", {}).get(key)
        checks.append(ev.disambiguation == expected_disambig)
    checks.append(grounded(r["narrative"]["text"], ev))

print(f"evidence-correctness + groundedness checks: {sum(checks)}/{len(checks)} passed")
assert all(checks), "evidence assembled by gather_evidence didn't match the real eval files"
print("NB06 gate (evidence correctness + groundedness): PASSED")

# %% [markdown]
# ## 5. Persist

# %%
(DATA).mkdir(parents=True, exist_ok=True)
(DATA / "investigation_eval.json").write_text(
    json.dumps(
        {
            "live_llm_reachable": live_llm_reachable,
            "results": results,
        },
        default=str,
    )
)
print("NB06 complete.")
