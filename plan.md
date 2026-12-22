# plan.md — Sensor Integrity Engine

Authoritative, numbered log of what's been decided, built, and measured. Negative results
and open items belong here, not swept away.

## §1 — Program context

SIE is one of three independent, standalone repos (AIP / AEE / SIE) that share a single
argument: AIP predicts asset failure, AEE prices the maintenance decision under a fixed
budget, SIE (this repo) audits whether the sensor readings both depend on can be trusted
at all. Zero code coupling between the three — see `docs/series/SERIES.md`. This file
tracks SIE's own decisions only.

## §2 — P0 charter (2026-11-30)

Problem framing, dataset scope, and the "contaminated decision" definition written into
`00_charter/README.md`. This is scoping work, not implementation — `01_instrument_health`
through `05_reporting` remain unstarted. Consistent with this program's W2 rule (never
decide/build more than one phase ahead of what's actually executed), no phase-1+ code was
written in this pass.

## §3 — Stage 0 audit findings adopted for SIE

A Stage 0 audit (2026-11-30, see `O:\my_workspace\projects\AUDIT_2026-11-30.md`) found two
items specific to this repo, both resolved in this P0 pass:

1. **Design Problem A resolved by evidence**: TEP's documented 20-fault taxonomy was
   checked directly and contains no sensor/instrument-fault class (IDV1-7 step, IDV8-12
   random-variation, IDV13 drift, IDV14/15/21 valve/actuator, IDV16-20 undocumented
   "Unknown"). This settles — not merely argues — that synthetic fault injection is
   necessary for every phase of this engine that uses TEP, not just preferred. Written up
   in `docs/adr/001-synthetic-fault-injection.md`.
2. **`langchain-ollama>=0.1` was pinned directly in `pyproject.toml`'s `dependencies`**,
   the same confirmed provider-abstraction violation found in AEE's `pyproject.toml` the
   same day — removed. Decision recorded in `docs/adr/007-llm-provider-abstraction.md`
   (numbered 007 to match the reference `.env.example` already made to it before this ADR
   existed). `langgraph` stays (transitive `langchain-core` pull is not a provider-
   specific client, per the same reasoning applied to AIP and AEE).

## §4 — 3W's instrument-fault relevance (resolved in §Phase 2, heading kept for history)

Unlike TEP, 3W was not checked at Stage 0 for whether its own event taxonomy includes
anything resembling a sensor/instrument fault. Flagged in `docs/DATA.md` and
`docs/LIMITATIONS.md` as genuinely unverified (not assumed clean or assumed absent) —
check when `02_disambiguation` actually needs the answer, and write a follow-up ADR if
the finding changes any design decision (e.g. if 3W offers a real-world, non-synthetic
validation path TEP can't).

**Resolved, 2026-11-30, when `02_disambiguation` actually needed the answer**: checked
directly via 3W's own `dataset/dataset.ini` — 10 event classes, all process/well faults,
same situation as TEP (no sensor-fault class). Used TEP's own real IDV1-20 process
faults for the process-fault side of disambiguation instead, not 3W — see the ADR-004
addendum to `docs/adr/001-synthetic-fault-injection.md` for the full resolution. This
heading originally said "flagged, not yet checked" — corrected 2026-12-10 after it was
found stale while reviewing the whole program before a machine switch; the real work
was done and recorded elsewhere, this section's own title just never got updated to
say so.

## §5 — Environment state, honestly (2026-11-30)

No dependency has been installed into the shared `aip_aee_sie_venv` for this repo yet, and
there is no installable package (`01_instrument_health` hasn't started). This section
exists so a future session doesn't assume a tested environment that was never actually
built — see `CLAUDE.md`'s Environment section for the same point stated as a standing
rule. The pending `start.ps1` fix (exporting `UV_PROJECT_ENVIRONMENT`, made earlier in the
program alongside AIP's and AEE's identical fix but never committed here until this P0
pass) is included in this pass's commit.

## §6 — Not yet decided

Everything phase-2-and-later (Phase 1's own taxonomy decision is now made — see §7): the
disambiguation method separating sensor fault from real process/asset fault
(`02_disambiguation`), the decision-contamination measurement mechanics beyond the
charter's locked definition (`03_decision_contamination`), and the agent-investigator's
evidence structure (`04_agent_investigator`). Each gets its own decision — and likely its
own ADR — when that phase actually starts, not pre-decided here.

## §7 — Phase 1 (`01_instrument_health`) implemented and run for real (2026-11-30)

Per the user's explicit instruction, moved to real implementation (not just charter/docs)
for the first time in this repo — SIE chosen over AEE for this (user's confirmed
recommendation): conceptually continuous with AIP's existing signal-processing work,
unlike AEE's from-scratch survival-analysis domain.

**Dataset access verified for real** (TEP, Harvard Dataverse DOI `10.7910/DVN/6C3JR1`) via
the Dataverse metadata API, not guessed — see `docs/DATA.md` for the exact file ids/URLs.
Only the two FaultFree files (~72MB) downloaded; the two Faulty files (~1.33GB, TEP's own
process faults) deliberately deferred to `02_disambiguation`, per W2.

**Development convention adopted**: notebook-first with jupytext pairing, matching AIP —
asked the user directly rather than assumed (`docs/adr/002-notebook-first-jupytext.md`).
Notebooks live at `01_instrument_health/nbNN_*.py` (phase folders are this repo's
top-level structure, unlike AIP's separate `notebooks/` tree).

**Package structure**: converted the existing flat `pyproject.toml` directly into
`sie_core` (`src/sie_core/`), the first of this engine's 2 capped packages — no
workspace-of-members machinery yet, since a second package (Phase 4's agent/reporting
code) doesn't exist yet and building that structure now would be deciding Phase 4 ahead
of itself (W2). New dependencies: `pyreadr` (reads TEP's `.RData` files without R —
hit the exact same Windows Smart App Control block AIP's `duckdb`/`ortools` did on its
compiled `librdata` extension; resolved the same way, via WSL2, no new investigation
needed), `requests`.

**Fault taxonomy and detection methods decided** — five fault types (bias, drift,
stuck-at, dropout, noise increase), cross-talk deliberately deferred to
`02_disambiguation` (it's a multi-sensor question, not single-sensor). Full rationale:
`docs/adr/003-instrument-fault-taxonomy.md`.

**A real, substantive finding, not just an implementation detail**: detector thresholds
tuned against synthetic iid Gaussian data (0% FP, 100% detection, all five fault types)
did not transfer cleanly to real TEP process variables. `bias`, `stuck_at`, and `dropout`
generalized without changes (0% FP on five real channels). `drift` and `noise_increase`
did not — real TEP channels carry genuine control-loop dynamics even fault-free, which a
fixed-baseline comparison can't distinguish from an actual fault. Tried a sliding baseline
and a per-channel self-calibrated threshold; both still false-positived on some real
channels — the non-stationarity is in the process itself, not an artifact of one
threshold choice. Decision: report this honestly rather than hide it behind a fudged gate
or cherry-picked channels — `01_instrument_health/nb02_health_checks_and_eval.py` gates
confidently on the three robust detectors and reports (without gating) drift/noise-
increase's real false-positive rate, both of which still reliably detect their own
injected fault at 100%. Full detail and the limitation's standing caveat:
`docs/adr/003-instrument-fault-taxonomy.md`, `docs/LIMITATIONS.md`.

**Also found and fixed during development, before it reached a committed notebook**: the
first `bias` detector tuning pass (threshold loosened for better synthetic-data
sensitivity) was never re-checked against real TEP channels and would have false-
positived on 2 of 5 of them — caught by actually running the full NB01→NB02 pipeline, not
by the disconnected terminal probes used during tuning. Fixed by raising both the
injection magnitude (`k`, 3.0→5.0) and the detection threshold (`z_thresh`, back to 4.0,
now validated against both real and synthetic data together, not either alone).

**Verification**: `uv pip install -e .` + dev group installed clean into the shared venv
(no conflicts with AIP's/AEE's packages). Both notebooks executed for real via WSL2 (no
native-Windows run attempted — `pyreadr`'s compiled extension hits the same Smart App
Control block `duckdb`/`ortools` did). `tests/test_injection_and_health.py` (12 tests,
synthetic-data gates) passes; AIP's own 60-test suite re-confirmed green in the same
shared venv after this install. Pre-commit hook and `ruff` clean.

## §8 — Phase 2 (`02_disambiguation`) implemented and run for real (2026-11-30)

Per the user's explicit instruction to continue SIE into Phase 2.

**3W checked first, per the charter's own standing requirement**: verified via 3W's
primary source (`dataset/dataset.ini`, not guessed) — 10 event classes, all
process/well faults, none a sensor fault, same situation as TEP. Resolves the open
question in `docs/DATA.md`/`docs/LIMITATIONS.md` from Phase 1 — addendum added to
`docs/adr/001-synthetic-fault-injection.md`. Consequence: Phase 2 uses TEP's own real
process faults (not 3W) as the process-fault side of the disambiguation — downloaded
`TEP_Faulty_Testing.RData` (837MB; `TEP_Faulty_Training.RData` not used — its fault
onset, ~sample 20, is too early for the detectors' baseline window; Testing's onset,
~sample 160, comfortably covers it, confirmed structurally against the real file).

**Disambiguation method** (`docs/adr/004-disambiguation-method.md`):
concurrent-anomaly-count across channels — a single-channel-isolated anomaly reads as
an instrument fault, a multi-channel-concurrent anomaly reads as a process fault.
**A real false start, caught before committing to a design, not after**: the first
version counted using all five of Phase 1's detectors and completely failed — a
genuinely clean TEP run and a single-channel bias injection both counted 4 of 5
channels "anomalous," because `drift`/`noise_increase`'s own real-data false-positive
problem (§7) swamped the signal entirely. Fixed by counting with only the three
detectors §7 already found robust on real data (`bias`, `stuck_at`, `dropout`).
Verified against real TEP data afterward: clean run → 0; single injected instrument
fault → 1; five real process faults (IDV1/4/8/13/19, chosen to span the taxonomy's
own categories) → 3-4 every time. A clean, wide gap, not a narrow threshold call.

**Known gap, inherited and explained, not hidden**: `noise_increase` doesn't trip any
of the three robust detectors, so it counts as 0 — indistinguishable from no fault.
Measured on real data: true for 3 of 5 tested channels for `noise_increase`
specifically (not all 5, not any other fault type). `02_disambiguation/
nb04_disambiguation_and_eval.py` reports this explicitly and excludes it from the
accuracy gate, rather than dropping the test case to make the numbers look cleaner.

**Real results**: synthetic validation (clean/single-channel/all-channel synthetic
cases) — 100% classification accuracy across all three classes. Real-data gate
(excluding the documented `noise_increase` gap): 20/20 non-`noise_increase`
instrument-fault cases correctly classified, 5/5 real process faults correctly
classified, the genuinely clean case correctly classified as no-fault.

**Verification**: 2 new notebooks (`nb03_tep_faulty_ingest.py`,
`nb04_disambiguation_and_eval.py`) executed for real via WSL2. 7 new tests
(`tests/test_disambiguation.py`) passing, 19 total in this repo now. AIP's 60-test
suite re-confirmed green in the shared venv after this install. Pre-commit hook and
`ruff` clean.

## §9 — Phase 3 (`03_decision_contamination`) implemented and run for real (2026-11-30)

Per the user's explicit instruction to continue SIE into Phase 3. The charter locks the
measurement method (clean vs. synthetic-fault-injected, same decision logic, report how
much and in which direction it moved) but leaves open what the decision itself is —
presented three options; the user chose the heaviest: **a tiny trained classifier**
predicting "process fault present" from raw sensor features, not a hand-tuned threshold
rule and not a reuse of Phases 1-2's own fault-aware code.

**Decision model** (`docs/adr/005-decision-contamination-method.md`):
`sklearn.linear_model.LogisticRegression` + `StandardScaler`, trained on real TEP labels
(FaultFree Training → label 0; Faulty Testing at IDV1/4/8/13/19 → label 0 pre-onset(160),
1 post-onset), 10 trailing-window `[mean, std]` features across the same 5-channel panel.
Trained on simulation runs 2-11 only — run 1 deliberately excluded, reusing NB01's and
NB03's existing fixtures directly for a clean held-out evaluation, no new ingest notebook
or download needed. New dependency `scikit-learn>=1.5` — notably did **not** hit the
Windows Smart App Control block every other compiled extension in this program has hit;
still run via WSL2 for consistency, not because it needed to be.

**Two real false starts, both caught before locking in a gate, not after**: (1) a plain
`LogisticRegression()` scored 0.776 raw training accuracy — exactly the majority-class
rate (77.2% of training windows are labelled positive, since a faulty run's post-onset
span is much longer than its pre-onset span), not real signal. Fixed with
`class_weight="balanced"`, gated on **balanced accuracy** instead (0.790, well above
chance). (2) Gating the false-alarm test on the classifier's binary call actually
*flipping* across 0.5 was also the wrong bar — evaluating deliberately early in each
fault's life (`onset + 15`, chosen so even `dropout`'s short span reaches the evaluated
window) means most real cases move the probability substantially without crossing the
threshold (87% moved toward "fault" vs. only 20% actually flipped). Re-gated on
**probability movement**, the literal thing the charter asks to measure; the flip rate is
still reported, honestly, as a separate, real fact.

**Measured, both directions, as the charter requires**: false-alarm direction (clean +
synthetic fault) — `bias`/`drift`/`noise_increase` moved the decision toward "fault" in
13/15 cases (87%, gated); `stuck_at`/`dropout` only 3/10 (30%, reported not gated, same
blind-spot pattern ADR-003/004 already found in these two fault types). Masking direction
(real process fault + synthetic fault on top) — **not gated, the first time this program
measures it**: 8/125 cases (6.4%) flipped a correctly-"fault" call back to "no fault,"
entirely concentrated in `stuck_at` (20%) and `dropout` (12%); `bias`/`drift`/
`noise_increase` masked nothing, ever (0/25 each) — faults that add energy/variance can
only make a channel look more anomalous, never less; only information-removing faults can
hide a real problem. This is the dangerous direction AIP's own `sensor_trust="unaudited"`
field exists to warn about, measured directly for the first time in this series.

**Verification**: 1 new notebook (`nb05_contamination_and_eval.py`) executed for real via
WSL2. New module `sie_core/decision.py` (`window_features`, `decision_delta`) with 6 new
tests (`tests/test_decision.py`), 25 total in this repo now. AIP's 60-test suite
re-confirmed green in the shared venv after this install. Pre-commit hook and `ruff` clean.

## §10 — Phase 4 (`04_agent_investigator`) implemented and run for real (2026-11-30)

Per the user's explicit instruction to continue SIE into Phase 4. The charter already
commits this phase to "a LangGraph agent that investigates flagged instruments and
proposes root cause" and ADR-007 already locked the LLM-abstraction shape — what this
phase decided (`docs/adr/006-agent-evidence-structure.md`) was the evidence structure
itself and whether anything needs human approval.

**Confirmed with the user**: no approval gate, unlike AIP's own work-order agent — AIP
gates because its agent creates an actionable, schedulable order; this agent only
proposes a root-cause narrative, nothing is enacted, so nothing needs approval first.

**New package `sie_agent`** (second of SIE's 2 capped packages, name already present in
`scripts/check_vocab.py`'s coupling list, not invented now), added to the same flat
`pyproject.toml` rather than a uv workspace-of-members — both packages share one
dependency set and are always installed together. New dependency: `pydantic-settings`,
for a minimal `Settings` object (same shape as AIP's own `aip_core.config.Settings`,
independently implemented). The agent gathers Phases 1-3's own real evaluation outputs
(`health_check_eval.json`, `disambiguation_eval.json`, `contamination_eval.json`) for a
given channel/fault case and synthesizes a grounded root-cause narrative — no new dataset,
no new measurement, pure synthesis of what's already been found.

**Caveats derived live from the eval JSONs, not hardcoded**: the "known limitation" flag
reads straight from `health_check_eval.json`'s own list; the "disambiguation mismatch"
flag is the *general* form of ADR-004's `noise_increase` gap (fires whenever the verdict
doesn't match the case's expected label, not hardcoded to one fault type); the masking
caveat aggregates `contamination_eval.json`'s `masking` dict by fault type live. Verified
against the real noise_increase/xmeas_9 case: both the known-limitation and
disambiguation-mismatch caveats fired correctly, matching Phase 1/2's own findings exactly.

**Two real findings, checked not assumed**: (1) no local LLM endpoint is reachable on
this machine — confirmed both by an earlier `curl` (refused, errno 7) and by NB06's own
attempt at a real call at run time; every case fell back to the rendered prompt, reported
honestly as `source="fallback"`, never disguised as a real narrative. Direct consequence:
the groundedness check could only be verified against that tautologically-grounded
fallback, not a genuine LLM response — noted as a real limitation, not swept past. (2)
Importing `sie_agent` failed on native Windows with the same Smart App Control block
every other compiled extension in this program has hit, this time via `langgraph`'s
transitive `ormsgpack` dependency — `scikit-learn` (Phase 3) didn't hit this, confirming
the block is per-extension, not predictable in advance. Resolved the same way, via WSL2.

**Verification**: 1 new notebook (`nb06_investigation_and_eval.py`) executed for real via
WSL2 against three real cases (robust instrument, known-limitation instrument, real
process fault) — gated on evidence correctness (matches the underlying eval JSONs
exactly) and groundedness (8/8 checks passed), reported-not-gated on whether a live
narrative was obtained (it wasn't, honestly). 12 new tests (`tests/test_agent.py`), 37
total in this repo now. AIP's 60-test suite re-confirmed green in the shared venv after
this install. Pre-commit hook and `ruff` clean.

## §11 — Phase 5 (`05_reporting`) implemented and run for real (2026-11-30) — final phase

Per the user's explicit instruction to continue SIE into Phase 5, the last phase in this
engine's own series. No new ADR — this phase aggregates and renders Phases 1-4's own real
findings, it doesn't make a new architectural decision on the scale of ADRs 001-007 (both
remaining reserved numbers were already filled by Phase 4). Added `sie_agent.report` to
the existing package (`sie_agent` already covers "Phase 4-5" per `CLAUDE.md`) — no third
package.

**Confirmed with the user**: the generated report is committed as a tracked file
(`05_reporting/sample_audit_report.md`) — the one deliberate exception to this program's
"data/processed/ is gitignored, always reproducible" convention, because a finished audit
report is this engine's actual deliverable, not an intermediate eval artifact.

**Scope: the full real case set** — all 25 instrument cases (5 channels × 5 fault types)
and all 5 real process faults (IDV1/4/8/13/19) = 30, not just Phase 4's 3 demo cases. Each
run through the existing, unmodified `sie_agent.graph.build_graph()` — no new
evidence-gathering or narration logic, this phase only aggregates and renders. Attempted
one real LLM call first (re-confirmed "still unreachable" at this run's time, not assumed
from Phase 4's own finding), then ran the bulk 30-case generation with `dry_run=True`
deliberately, stated in the report's own methodology section, not hidden.

**A real arithmetic correction, caught by actually running it, not guessed**: the masking
caveat's expected count was first reasoned as 8 (`stuck_at`'s 5 masked cases +
`dropout`'s 3, from ADR-005's own 125-case cross-product). Running the real aggregation
showed 10. The caveat in `gather_evidence` fires per **fault type**, not per the specific
`(fault_number, channel)` combination that actually masked in ADR-005's test — so it
fires identically across all 5 channels of `stuck_at` and all 5 of `dropout` once that
fault type's aggregate masking rate is above zero, giving 5+5=10, not 5+3=8. Corrected the
gate to the real, re-derived number rather than forcing the wrong one.

**Gated on three aggregate counts matching Phases 1-3's own independently measured
findings exactly** (not "did it run"): known-limitation caveat 10/30 (drift +
noise_increase × 5 channels, matches `health_check_eval.json`'s own list exactly);
disambiguation-mismatch caveat 3/30 (matches ADR-004's own "noise_increase missed on 3 of
5 channels" finding exactly); masking caveat 10/30 (per the correction above). All three
passed.

**Verification**: 1 new notebook (`nb07_audit_report.py`) executed for real via WSL2,
producing a 30-case, ~21KB audit report. New module `sie_agent/report.py`
(`format_case`, `summarize`, `render_markdown`, `generate_audit_report`) with 9 new tests
(`tests/test_report.py`), 46 total in this repo now. AIP's 60-test suite re-confirmed
green in the shared venv. Pre-commit hook and `ruff` clean. This completes all 5 phases
of SIE's own series.

---

## §12 — README's LLM-reachability claim re-scoped to the run it describes (2026-12-13)

The Phase 4 description said *"No local LLM endpoint was reachable on this machine
(checked, not assumed), so every narrative produced so far is the rendered evidence
prompt itself, reported honestly as a fallback."* That was true and carefully checked
when written. It is no longer true as a present-tense statement: a local endpoint
(`mistral` via Ollama, reached from WSL2) now runs on the primary workstation, and AEE's
own agent produced 95/95 genuine model responses through it.

The fallback statement about **this engine's recorded results is still accurate** — SIE's
phases have not been re-run against that endpoint. So the fix was to re-scope the claim,
not to drop it: it now says no endpoint was reachable *at the time of those runs*, and
adds that one has since been set up but that these results remain fallback-sourced and
are labelled that way "rather than quietly refreshed."

This is the honest reading. Quietly deleting the sentence would have implied the
narratives were model-generated; deleting the fallback label would have been worse. The
alternative — re-running Phases 4 and 5 against the live endpoint so the narratives
become real model output — is a real improvement and is **left as an open item for the
repo owner**, not done unprompted: it would change this engine's committed deliverable
(`05_reporting/sample_audit_report.md`) and that is a decision, not a cleanup.

---

## §13 — Phases 4-5 re-run against a live LLM (2026-12-13)

§12 left this as an open item for the repo owner, since it would change this engine's
committed deliverable. They asked for it, so it was done.

**Setup.** A gitignored `.env` pointing at `http://localhost:11435/v1` with
`SIE_LLM_MODEL=mistral` — not the module default of `llama3.1:8b`, which is not pulled on
this machine, and not the usual port 11434, which the Windows-side Ollama holds and which
is unreachable from WSL2 (see AEE's `CLAUDE.md` for that whole diagnosis). No code change
was needed for the endpoint: ADR-007's abstraction means model and URL are configuration.

**One real code change.** `nb07_audit_report.py` probed for a live endpoint and then
passed `dry_run=True` **unconditionally** — a deliberate earlier call made when nothing was
reachable, but one that would have ignored a live model forever. It now passes
`dry_run=not live_llm_reachable_now`, so the notebook follows its own probe instead of
forcing an outcome. NB06 already invoked the graph with `dry_run=False` and needed no code
change, only prose: both notebooks had text asserting flatly that no endpoint was
reachable, which was a run-specific fact written as a standing one.

**Result: 33/33 genuine model narratives, 0 fallbacks** — 3 cases in NB06 (gate 8/8
passed, including the live caveat derivation still firing correctly on the real
`noise_increase`/`xmeas_9` case) and 30 in NB07 (gate passed). `mistral` ran 100% on the
RTX 4060 Ti.

**The more interesting result is what did not change.** All three aggregate caveat counts
came back **identical** to the fallback run — 10/30, 3/30, 10/30 — and the committed
report is the same **286 lines**, differing only in its provenance labelling. Every finding
this engine makes is derived from Phase 1-3's measured evidence, never from the narrative,
so swapping a rendered prompt for real model prose moved nothing. That the narrative was
always decorative to the audit's conclusions is now demonstrated rather than claimed.

**Two things this did *not* fix, both recorded in `docs/LIMITATIONS.md` rather than quietly
dropped.** First, it removed the tautology in the groundedness check — `grounded` had only
ever been run against a prompt templated from the evidence it was checked against — but it
did not make the check stronger. `grounded` only tests that the `channel` and `fault_type`
strings *appear* in the narrative: a mention check, not an entailment check. A fluent
fabrication naming the right channel would still pass. So the check has still never caught
a real hallucination and largely cannot; reading 33/33 as evidence of faithfulness would be
precisely the overclaim this repo exists to avoid. Second, the committed report contains
**no narrative text in either mode** — the live branch points at a gitignored raw-results
JSON. That is `report.py`'s deliberate design (non-deterministic prose does not belong in a
committed artifact), but its consequence is only visible now: a reader still cannot see a
single generated narrative. Changing that is a design decision about the deliverable, not
part of running the phases, so it was left alone and flagged.

**Verified:** 46 passed, ruff clean, vocabulary and coupling hook clean. Both notebooks
executed for real via WSL2 (exit 0).

---

## §14 — Narratives embedded in the audit report, and a probe bug found doing it (2026-12-13)

§13 flagged that the committed report carried **no narrative text in either mode** — the
live branch pointed at `data/processed/audit_report_cases.json`, which is gitignored — so a
reader of this repo could not see a single generated narrative. The repo owner asked for
them to be embedded, so they are.

**What changed.** `format_case` now embeds a real model narrative in full, as a markdown
blockquote under the case's evidence. The **fallback** branch still does not embed its
text, and that is the same rule as before rather than an exception to it: a fallback
"narrative" *is* the rendered prompt, templated from the very evidence printed directly
above it, so embedding it would repeat that evidence 30 times for nothing. The module
docstring previously justified not printing "the full rendered prompt"; that reasoning was
always about the fallback, and it still holds. Two tests were added to pin both directions
— real text embedded, fallback text absent — and one existing assertion was corrected,
since it matched the methodology sentence including a trailing period that moved.

**The honesty cost is stated in the artifact itself.** The committed report now contains
prose that is **not reproducible verbatim**; a re-run produces different wording from
identical evidence. The methodology section says so, and a test asserts that it says so.
Everything a claim rests on — evidence, caveats, every count — is still exactly
reproducible.

**A real bug found by the regeneration failing.** The first re-run after the change came
back `live LLM reachable this run: False` and silently produced the fallback report, from a
healthy endpoint. Cause: `nb07`'s probe used `timeout=5`, which is long enough for a TCP
connect but nowhere near long enough for a **cold model load** — `mistral` had simply been
evicted from VRAM between runs. So the probe could not distinguish "no endpoint" from
"endpoint present, model loading", and a false negative there degrades the entire 30-case
run without erroring. Raised to `timeout=180`, matching what the bulk run itself tolerates,
with the reason recorded inline.

**This also corrects §13's own account.** That run's 33/33 was real, but it only reached the
model because an earlier manual test had left `mistral` warm — not because the probe was
sound. The probe was already broken then; the warm model hid it. Said plainly: §13's result
stands, its implied claim that the notebook reliably detects a live endpoint did not, and
only a regeneration that happened to start cold exposed the difference.

**Verified:** report regenerated at 38,871 chars with 30 embedded narratives (up from a
16,187-char pointer version), all three aggregate gates passing with **identical** counts
for the third time — 10/30, 3/30, 10/30 — across one fallback and two live runs. Full suite
48 passed, ruff clean, vocabulary and coupling hook clean.

---

## §15 — Standing rule 12 contradicted this repo's own deliverable (2026-12-22)

**The worst kind of stale doc: a binding rule that is factually false.** Asked to check all
three projects and the local LLM nine days on. This repo was clean, in sync, nothing
pending. But standing rule 12 in `CLAUDE.md` still read:

> **No local LLM endpoint is reachable on this machine** (checked, not assumed …). Every
> `sie_agent.narrate.narrate()` call so far has returned `source="fallback"`, not `"llm"` …

Both halves stopped being true on 2026-12-13, when §13 and §14 ran phases 4-5 against the
live model: **33/33 genuine narratives, 0 fallbacks** (3 in NB06, 30 in NB07; `86831b4`,
`09c6989`). The committed deliverable `05_reporting/sample_audit_report.md` states
`| Narratives generated by a live LLM | 30 |`, carries 30 "generated by a live LLM this
run" markers and embeds all thirty narratives as blockquotes — all re-read from the file
before this correction was written, not taken from memory.

**So the brief contradicted the deliverable sitting two directories away.** A session
reading rule 12 would conclude the endpoint was not worth probing and would ship fallback
narratives believing that was correct — the precise failure §14 already caught once, when
`nb07`'s 5s probe read a cold model load as "no endpoint" and silently degraded a whole
30-case run.

**Why it was missed.** `docs/LIMITATIONS.md` *was* corrected on 2026-12-13 — line 82 reads
"The reachability statement above is therefore historical, not current." The fix landed in
the limitations doc and not in the brief that an agent actually reads first. Worth
remembering as a pattern: correcting one document is not correcting the repo.

**What changed.** Rule 12 now states the endpoint *is* reachable, names the port, model,
figures and commits, and points at the deliverable. **The discipline in its second half is
kept verbatim and still binding** — never report or imply a real model-generated narrative
exists until a `source` field actually says `"llm"`; `source="fallback"` stays a correct,
honest outcome whenever the endpoint is down. Only the factual premise was wrong, and the
old claim is quoted in place so the string is recognisable as stale wherever else it turns
up.

**New rule 16** records the repo owner's GPU policy, decided 2026-12-22: a model occupies
VRAM **only when one of these projects needs it**, because the GPU is shared with other LLM
applications and with games. The service not being up after a reboot is therefore correct
behaviour — **no logon autostart, no raised `OLLAMA_KEEP_ALIVE`, no `vmIdleTimeout`** — with
the on-demand warm-up command given instead. Full diagnosis and measurements live in AEE's
`CLAUDE.md` and `plan.md` §17 (same machine, same service), not duplicated here.

Verified before committing: the warm-up command run from a full `wsl --shutdown` (200 in
9s), then a real `narrate(dry_run=False)` returning `source="llm"` with `mistral` at
`100% GPU`. No code, test, or measured figure changed; `NUMBERS.md` untouched.
