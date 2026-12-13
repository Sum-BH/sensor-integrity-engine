# docs/LIMITATIONS.md

Seeded now, grows every phase. Refusal over hallucination — a limitation recorded honestly
is a project asset, not an embarrassment.

## Every TEP-based instrument fault is synthetic, by construction

TEP's documented 20-fault taxonomy contains no sensor/instrument-fault class (see
`docs/adr/001-synthetic-fault-injection.md`), so every instrument fault this engine
trains or evaluates against on TEP is synthetically injected. Any detection/
disambiguation result measured against TEP demonstrates performance against *this
engine's own injected fault model*, not against a naturally-occurring, independently
labelled instrument fault. This must be stated next to every such result, not implied
away by describing it simply as "a sensor fault" without the qualifier.

## Drift and noise-increase detectors false-positive on some real TEP channels

Found while actually running `01_instrument_health` against real TEP process
variables (2026-11-30), not assumed in advance: `bias`, `stuck_at`, and `dropout`
generalize cleanly from synthetic-noise tuning to real data (0% false positives on
five real channels tested). `drift` and `noise_increase` do not — real TEP process
variables carry genuine control-loop dynamics even in "fault-free" runs, which a
fixed-baseline comparison can't distinguish from an actual fault. A sliding baseline
and a per-channel self-calibrated threshold were both tried during development and
both still false-positived on some real channels, because the non-stationarity is in
the process itself, not an artifact of one particular method. **Any "drift detected"
or "noise increase detected" claim on real (not synthetic) data must be read with
this caveat**: it may be genuine natural process variation, not a sensor fault. See
`docs/adr/003-instrument-fault-taxonomy.md` for the full finding and what a future fix
would need (a model of expected process dynamics to subtract before testing, most
likely). `bias`, `stuck_at`, and `dropout` carry no such caveat.

## 3W has no instrument-fault class either (resolved, 2026-11-30)

Checked at the start of `02_disambiguation`, per this file's own standing note: 3W's
10 event classes (see `docs/DATA.md`) are all process/well faults, none a sensor
fault — same situation as TEP. 3W does not offer a stronger real-world instrument-
fault validation path than TEP's injected faults do. No longer an open question.

## Disambiguation (`concurrent_anomaly_count`) inherits noise_increase's own gap

`02_disambiguation`'s method (ADR-004) counts channels flagged by the three
detectors proven robust on real data (`bias`, `stuck_at`, `dropout` — deliberately
excluding `drift`/`noise_increase`, whose own real-data false-positive problem,
above, would otherwise swamp the signal). Direct consequence, verified on real
data: a `noise_increase`-type instrument fault doesn't trip any of the three
robust detectors, so it counts as 0 — indistinguishable from no fault at all. Found
on 3 of 5 tested channels for `noise_increase` specifically (not all 5, and not any
other fault type). **Any disambiguation result involving `noise_increase` must
carry this caveat**: a missed classification there may just mean the method can't
see that fault type at all, not that no fault existed.

## Stuck-at and dropout can mask a real process fault from a downstream decision

Measured in `03_decision_contamination` (2026-11-30), not assumed: a naive classifier
trained to call "process fault present" from raw sensor features can have that call
flipped back to "no fault" by an instrument fault on top of an already-faulty signal.
Not evenly spread across fault types — `stuck_at` masked 5/25 tested cases (20%),
`dropout` masked 3/25 (12%), while `bias`/`drift`/`noise_increase` masked 0/25 every
time. This makes physical sense: faults that *add* visible energy/variance can only make
a channel look more anomalous, never less; faults that *remove* information
(stuck-at freezing a value, dropout blanking it) are the only kind that can hide a real
problem. **Any claim that a downstream decision is "safe" from sensor contamination must
check this masking direction specifically, not just the false-alarm direction** — a
method that only checks for false alarms would miss this entirely. See
`docs/adr/005-decision-contamination-method.md` for the full measurement and the
false-alarm-direction result (gated on probability movement toward "fault," not a binary
call-flip — evaluating this early in a fault's life, most individual cases move the
probability substantially without yet crossing the call threshold).

## No local LLM endpoint was reachable to test the investigation agent against

Checked, not assumed (2026-11-30): `curl` to `localhost:11434` was refused outright, and
`04_agent_investigator`'s own notebook confirmed the same at run time by attempting a real
call. Every case in that run fell back to the rendered prompt
(`sie_agent.narrate.narrate`'s own documented fallback behavior, ADR-006/007) rather than
an actual model-generated narrative. **Any claim this phase makes about a "root-cause
narrative" must state whether it came from a real LLM response or the fallback.**

**Updated 2026-12-13 — both phases re-run against a live endpoint.** `mistral`, served from
an Ollama service inside WSL2, answered every call: 3/3 cases in NB06 and 30/30 in NB07,
all `source="llm"`. The reachability statement above is therefore historical, not current,
and the notebooks now probe on each run and follow the result rather than forcing either
path.

**What that did and did not fix, stated precisely, because the difference matters.** It
removed the tautology: `sie_agent.evaluation.grounded` had only ever been run against the
rendered prompt, which is templated from the very evidence it is checked against, so
passing was guaranteed by construction. It has now passed against 33 genuine,
non-deterministic model responses, which is a real exercise of the check.

It did **not** make the check stronger than it is. `grounded` tests only that the
evidence's `channel` and `fault_type` strings *appear somewhere* in the narrative text — a
mention check, not an entailment check. A fluent fabrication that names the right channel
and the right fault type while inventing an unsupported root cause would still pass. So
the original concern survives in a sharper form: **the check has still never caught a real
hallucination, and by construction it largely cannot.** No case in the live run failed it,
which is consistent both with the model behaving well and with the check being too weak to
notice if it hadn't. Treating 33/33 as evidence of faithfulness would be exactly the kind
of overclaim this file exists to prevent. See
`docs/adr/006-agent-evidence-structure.md`.

**A second thing the live run surfaced, since resolved.** The committed report
(`05_reporting/sample_audit_report.md`) contained **no narrative text in either mode** — the
live branch pointed at `data/processed/audit_report_cases.json`, which is gitignored — so a
reader of this repo could not see a single model-generated narrative. On the repo owner's
instruction the real narratives are now embedded in full (§14). The fallback branch still
does not embed its text, and deliberately so: that "narrative" is the rendered prompt,
templated from the very evidence printed directly above it.

**The cost of that choice, stated plainly:** the committed report now contains prose that
is **not reproducible verbatim** — a re-run produces different wording from identical
evidence. The report says so in its own methodology section. Everything a claim in this
repo actually rests on — the evidence, the caveats, every count — remains exactly
reproducible; only the prose is not, and nothing depends on it. That is demonstrable rather
than asserted: across a fallback run and two live runs, all three aggregate caveat counts
were identical every time.

## The masking caveat is per fault type, not per specific masked instance

`sie_agent.tools.gather_evidence`'s masking caveat fires for every channel of a fault
type whose *aggregate* masking rate (across ADR-005's full 125-case cross-product) is
above zero — not only the specific `(real fault, channel)` combinations that actually
masked in that measurement. Found while building `05_reporting`'s aggregate gate: the
report shows 10 cases (all 5 channels of `stuck_at` + all 5 of `dropout`) carrying this
caveat, not 8 (the literal count of masked cases ADR-005 measured, 5+3). **Read the
caveat as "this fault type is known to be capable of masking," not "this exact channel
was observed masking"** — the per-channel-and-fault-number detail lives in
`contamination_eval.json`'s own `masking` dict, not in this rolled-up caveat.

## This engine's fleet is two public benchmarks, not a real operator's instrumentation

Same framing as AEE's equivalent limitation: results here demonstrate a method on TEP and
3W, not a validated audit of any specific real plant's instrumentation. Never framed as
"this is what your sensors are doing" — only as "this is what this method finds on these
public benchmarks, and how confident that finding can honestly be."

## No LLM runtime hardcoded; the audit report is 30 real cases, still no live LLM

`04_agent_investigator` and `05_reporting` are both implemented (`sie_agent`, ADR-006) and
respect `docs/adr/007-llm-provider-abstraction.md`'s provider-abstraction decision
throughout — no provider-specific client anywhere, raw HTTP against a configurable
`SIE_LLM_BASE_URL` only. `05_reporting/sample_audit_report.md` covers all 25 instrument
cases and 5 real process faults measured so far — but still no live LLM endpoint was
reachable when it was generated (re-confirmed at that run's own time, not assumed from
Phase 4), so every one of its 30 "narrative" entries is the evidence itself, not
model-generated prose. If this report is ever regenerated on a machine with a reachable
endpoint, its methodology section's own text will say so — don't assume the committed
copy's absence of live narratives is permanent.
