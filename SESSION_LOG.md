# SESSION_LOG.md

Chronological journal of what actually happened. Distinct from `plan.md` (which records
decisions and rationale) — this records mechanics and sequence.

## 2026-11-30

- **Scaffolded** (earlier in the three-repo program, before this P0 pass): phase folders
  00-05, `pyproject.toml`, `README.md`, `LICENSE`. Then **Stage 2**: joined the shared
  `aip_aee_sie_venv`, got the byte-identical pre-commit vocabulary/coupling hook and
  `docs/series/SERIES.md`, `.gitignore`/`.gitattributes`/`.env.example`/`start.ps1`.
  Committed and pushed at both points (`2190724`, `02ac7b4`).
- **P0 charter, this pass.** Moved here directly from AEE's P0 charter completion, per
  this program's stage sequence (Stage 5 = SIE P0, next after AEE's Stage 4). Adopted two
  Stage-0-audit findings specific to this repo: resolved Design Problem A by evidence
  (TEP's 20-fault taxonomy has no sensor-fault class, so synthetic injection is
  necessary, not just preferred) and removed the `langchain-ollama` pin. Wrote
  `00_charter/README.md` (which instruments/decisions are in scope, the locked
  "contaminated decision" measurement definition, locked two-dataset scope),
  `docs/adr/001-synthetic-fault-injection.md` and `docs/adr/007-llm-provider-abstraction.md`
  (numbered 007 to match `.env.example`'s pre-existing forward reference; plus
  `000-template.md` and an index), `docs/DATA.md`, `docs/LIMITATIONS.md`, `CLAUDE.md`,
  `plan.md`, this file. Flagged, not resolved: whether 3W's own event taxonomy includes
  anything resembling an instrument fault — unlike TEP, this was never checked. Folded in
  a small pending fix: `start.ps1`'s `UV_PROJECT_ENVIRONMENT` export, made earlier in the
  program alongside AIP's and AEE's identical fix but left uncommitted here until now.
  Deliberately did **not** scaffold any `01_instrument_health`+ code — P0 is charter and
  decisions only, per this program's rule against deciding/building more than one phase
  ahead of what's actually executed.
- **Next**: stage and commit the above, show the file list, stop for approval — same
  pattern as every stage in this program so far. This completes Stage 5 and, with it, the
  P0 charter for all three repos in the series.
- Committed (`81ca6e0`) and pushed.
- **Phase 1 (`01_instrument_health`) implemented and run for real.** Per the user's
  explicit instruction to move to Phase 1 implementation in AEE or SIE, with SIE chosen
  (recommendation given and confirmed: conceptual continuity with AIP's signal-processing
  work, vs. AEE's from-scratch survival-analysis domain). Went through plan mode first —
  genuine greenfield work (dataset acquisition, package structure, fault taxonomy), not a
  continuation of existing code — and verified TEP's actual dataset access via the
  Harvard Dataverse metadata API before planning around it (confirmed 4 real `.RData`
  files, exact ids/URLs; only needed the 2 FaultFree ones for this phase, ~72MB). Asked
  the user directly whether SIE should adopt AIP's notebook-first/jupytext convention —
  confirmed yes. Converted SIE's flat `pyproject.toml` into `sie_core` (`src/sie_core/`),
  the first of its 2 capped packages (`data.py`, `injection.py`, `health.py`, `paths.py`).
  `pyreadr` (reads `.RData` without R) hit the identical Windows Smart App Control block
  `duckdb`/`ortools` did on AIP — resolved the same way, via WSL2, no new investigation
  needed. Implemented and empirically tuned 5 synthetic instrument-fault types (bias,
  drift, stuck-at, dropout, noise increase) and their matching detectors — iteratively,
  catching and fixing real tuning bugs along the way (an internally-inconsistent bias
  threshold that never actually caught its own injected fault; a drift threshold that
  false-positived 55% of the time on clean synthetic data before widening the window).
  Then ran the full pipeline against **real** TEP process variables and found something
  the synthetic-only tuning couldn't have shown: `bias`/`stuck_at`/`dropout` generalize
  cleanly to real data, but `drift`/`noise_increase` false-positive on some real channels
  because TEP's own "fault-free" process variables carry genuine control-loop dynamics a
  fixed-baseline test can't distinguish from a real fault. Tried a sliding baseline and a
  per-channel self-calibrated threshold; neither fixed it, confirming the non-stationarity
  is in the process itself. Decided to report this honestly rather than hide it behind a
  fudged gate or cherry-picked channels — NB02 gates confidently on the three robust
  detectors and reports (without gating) the other two's real false-positive rate. Also
  caught one more real regression this way: a bias-threshold retuning pass for synthetic-
  data sensitivity was never re-checked against real channels and would have false-
  positived on 2 of 5 of them — fixed by raising both the injection magnitude and
  detection threshold together, validated against real and synthetic data at once this
  time. Wrote `docs/adr/002-notebook-first-jupytext.md`, `003-instrument-fault-taxonomy.md`,
  updated the ADR index, `docs/DATA.md`, `docs/LIMITATIONS.md`, `CLAUDE.md`, `plan.md`,
  `README.md`, created `NUMBERS.md` (SIE's first measured figures) and
  `tests/test_injection_and_health.py` (12 tests, synthetic-data gates). Verified: clean
  install into the shared venv (AIP's own 60-test suite re-confirmed green afterward),
  both notebooks executed for real via WSL2, pre-commit hook and ruff clean.
- **Next**: stage and commit the above, show the file list, stop for approval — same
  pattern as every stage in this program.
- Committed (`d78c839`) and pushed.
- **Phase 2 (`02_disambiguation`) implemented and run for real.** Per the user's
  explicit instruction to continue SIE into Phase 2. Went through plan mode again
  (genuine greenfield: a second dataset decision, a new methodology). Checked 3W's
  instrument-fault relevance first, per the charter's own standing requirement —
  verified via 3W's own `dataset/dataset.ini`: 10 event classes, all process/well
  faults, none a sensor fault, same situation as TEP. Resolved the open question
  from Phase 1 with an addendum to `docs/adr/001-synthetic-fault-injection.md`.
  Consequence: used TEP's own real IDV1-20 process faults (downloaded
  `TEP_Faulty_Testing.RData`, 837MB — Training's fault onset was too early for the
  detectors' baseline window, confirmed structurally before downloading the wrong
  file) as the process-fault side of the disambiguation, not 3W. Designed
  `concurrent_anomaly_count`/`classify` (ADR-004) — a real false start caught before
  committing to the design: counting with all five of Phase 1's detectors failed
  outright, because `drift`/`noise_increase`'s own real-data false-positive problem
  (Phase 1's finding) swamped the one-channel-vs-many-channels signal entirely (a
  clean run and a single injected fault both counted 4/5 channels anomalous). Fixed
  by counting with only the three detectors already proven robust — verified
  against real TEP data afterward: clean run → 0, single instrument fault → 1, five
  real process faults (IDV1/4/8/13/19) → 3-4, every time, a clean wide gap. Reported
  (not hidden) the direct consequence: `noise_increase` doesn't trip any of the
  three robust detectors, so it's invisible to this method — true on 3 of 5 real
  channels tested. Real-data gate (excluding that documented exception): 20/20
  instrument faults, 5/5 process faults, correctly classified. Updated
  `docs/DATA.md`, `docs/LIMITATIONS.md`, `CLAUDE.md`, `plan.md`, `README.md`,
  `NUMBERS.md`, the ADR index, wrote `docs/adr/004-disambiguation-method.md`,
  `tests/test_disambiguation.py` (7 new tests, 19 total). Verified: both notebooks
  executed for real via WSL2, full test suite green, AIP's own suite re-confirmed
  green in the shared venv, pre-commit hook and ruff clean.
- **Next**: stage and commit the above, show the file list, stop for approval —
  same pattern as every stage in this program.
- Committed (`03c4917`) and pushed.
- **Phase 3 (`03_decision_contamination`) implemented and run for real.** Per the
  user's explicit instruction to continue SIE into Phase 3. Went through plan mode
  again: the charter locks the measurement method but leaves the downstream decision
  itself undecided, so presented three options (a threshold/control-limit alarm, reusing
  Phases 1-2's own fault-aware code, or a fresh tiny trained classifier) and the user
  picked the heaviest -- a classifier predicting "process fault present" from raw sensor
  features, naive about sensor trust by construction. Trained
  `sklearn.linear_model.LogisticRegression` + `StandardScaler` on real TEP labels
  (FaultFree Training + Faulty Testing at IDV1/4/8/13/19), 10 trailing-window
  [mean, std] features, simulation runs 2-11 only -- run 1 deliberately excluded from
  training so NB01's and NB03's existing fixtures could be reused directly as a clean
  held-out evaluation set, no new ingest notebook or download needed. New dependency
  `scikit-learn` -- notably did **not** hit the Windows Smart App Control block every
  other compiled extension in this program has hit; still run via WSL2 for consistency,
  not necessity. Two real false starts, both caught before locking in a gate: a plain
  logistic regression scored 0.776 raw training accuracy, which turned out to be
  exactly the majority-class rate on this 77%-positive imbalanced label set, not real
  signal -- fixed with `class_weight="balanced"`, re-gated on balanced accuracy (0.790).
  Then gating the false-alarm test on the classifier's binary call actually flipping
  across 0.5 also turned out to be the wrong bar -- evaluating deliberately early in
  each fault's life (`onset + 15`) meant most real cases moved the probability
  substantially without crossing the threshold (87% moved toward "fault," only 20%
  flipped) -- re-gated on probability movement instead, the literal thing the charter
  asks to measure. Measured both directions the charter requires, as separate facts:
  false-alarm (clean + synthetic fault) gates confidently on bias/drift/noise_increase
  (87%) and reports, not gates, stuck_at/dropout (30%); masking (real process fault +
  synthetic fault on top) -- not gated at all, the first time this program measures
  this direction -- found `stuck_at`/`dropout` can mask a real, already-occurring
  process fault in a meaningful fraction of cases (20%/12%), while `bias`/`drift`/
  `noise_increase` never do (0% every time), a genuinely informative, physically
  sensible asymmetry: only information-removing faults can hide a real problem. Wrote
  `docs/adr/005-decision-contamination-method.md`, an addendum to
  `docs/adr/003-instrument-fault-taxonomy.md` resolving the charter's original
  "cross-talk" wording (superseded by ADR-003/004 together, not still open), updated
  the ADR index, `docs/DATA.md`, `docs/LIMITATIONS.md`, `CLAUDE.md`, `plan.md`,
  `README.md`, `NUMBERS.md`, created `src/sie_core/decision.py`
  (`window_features`, `decision_delta`) and `tests/test_decision.py` (6 new tests, 25
  total). Verified: both notebooks' real-data chain still intact, NB05 executed for
  real via WSL2, full test suite green, AIP's own suite re-confirmed green in the
  shared venv, pre-commit hook and ruff clean.
- **Next**: stage and commit the above, show the file list, stop for approval —
  same pattern as every stage in this program.
- Committed (`a601e5b`) and pushed.
- **Phase 4 (`04_agent_investigator`) implemented and run for real.** Per the user's
  explicit instruction to continue SIE into Phase 4. Went through plan mode again: the
  charter already commits this phase to a LangGraph agent that investigates flagged
  instruments and proposes root cause, and ADR-007 already locked the LLM-abstraction
  shape -- what this phase actually decided was the evidence structure and whether
  anything needs human approval. Asked the user directly (mirroring AIP's own
  work-order agent, which gates behind a structural approval interrupt because it
  creates an actionable order) -- confirmed no approval gate here, since this agent
  only proposes a narrative, nothing is enacted. Scaffolded `sie_agent`, SIE's second
  of two capped packages (name already present in `scripts/check_vocab.py`'s coupling
  list, not invented now), added to the same flat `pyproject.toml` rather than a new
  uv workspace-of-members. New dependency `pydantic-settings` for a minimal `Settings`
  object mirroring AIP's own `aip_core.config.Settings`. The agent gathers Phases
  1-3's own real eval outputs (health_check_eval.json, disambiguation_eval.json,
  contamination_eval.json) for a given channel/fault case and synthesizes a grounded
  root-cause narrative -- no new dataset, pure synthesis. Caveats are derived live from
  those eval files, not hardcoded: the disambiguation-mismatch caveat is the general
  form of ADR-004's noise_increase gap, and it fired correctly on the real
  noise_increase/xmeas_9 test case, matching Phase 1/2's own findings exactly. Two real
  findings, checked not assumed: no local LLM endpoint is reachable on this machine
  (confirmed by curl and by the notebook's own real call attempt -- every case fell
  back to the rendered prompt, reported honestly as `source="fallback"`, never
  disguised as a real narrative); and importing `sie_agent` hit the same Windows Smart
  App Control block every other compiled extension in this program has hit, this time
  via langgraph's transitive `ormsgpack` dependency (scikit-learn, Phase 3, didn't hit
  this -- confirms the block is per-extension, not predictable in advance). Resolved
  the same way, via WSL2. Wrote `docs/adr/006-agent-evidence-structure.md`, updated the
  ADR index (no numbers left reserved), `docs/DATA.md`, `docs/LIMITATIONS.md`,
  `CLAUDE.md`, `plan.md`, `README.md`, `NUMBERS.md`, created `src/sie_agent/`
  (`settings.py`, `tools.py`, `narrate.py`, `graph.py`, `evaluation.py`) and
  `tests/test_agent.py` (12 new tests, 37 total). Verified: NB06 executed for real via
  WSL2 against three real cases, gated on evidence correctness (8/8) and groundedness,
  full test suite green, AIP's own suite re-confirmed green in the shared venv,
  pre-commit hook and ruff clean.
- **Next**: stage and commit the above, show the file list, stop for approval —
  same pattern as every stage in this program.
- Committed (`2ba053b`) and pushed.
- **Phase 5 (`05_reporting`) implemented and run for real -- the final phase in SIE's
  own series.** Per the user's explicit instruction to continue SIE into Phase 5. Went
  through plan mode again, mainly to settle one product question: asked the user
  whether the generated audit report should be committed as a tracked file or follow
  the rest of this repo's gitignored-data convention -- confirmed committed, as the one
  deliberate exception, since a finished audit report is this engine's actual
  deliverable, not an intermediate eval artifact. Scoped the report to all 30 real
  cases measured so far (25 instrument + 5 real process fault), not just Phase 4's 3
  demo cases -- each run through the existing, unmodified graph, no new
  evidence-gathering or narration logic. Attempted one real LLM call first (still
  unreachable, re-confirmed at this run's own time), then ran the bulk generation with
  dry_run=True deliberately, stated in the report's own methodology section. A real
  arithmetic correction, caught by actually running the aggregation rather than
  guessed: the masking caveat's expected count was first reasoned as 8 (ADR-005's own
  literal masked-case counts, 5+3), but the real number came out 10 -- the caveat fires
  per fault type, across all 5 channels, once that type's aggregate masking rate is
  above zero, not only the specific channels that happened to mask in ADR-005's own
  125-case test. Corrected the gate to the real, re-derived number. Gated on three
  aggregate counts matching Phases 1-3's own independently measured findings exactly
  (known-limitation 10/30, disambiguation-mismatch 3/30, masking 10/30) -- all three
  passed. Polished the report's own formatting once it was clear a raw Python dict
  repr dump wasn't fit for a committed, human-readable deliverable -- added rounding
  and clean key=value rendering before finalizing. No new ADR -- this phase aggregates
  and renders, it doesn't make a new architectural decision, and both reserved ADR
  numbers were already filled by Phase 4. Wrote `docs/LIMITATIONS.md` (two new
  sections: no live LLM for the audit report either, and the masking-caveat-granularity
  finding), `CLAUDE.md`, `plan.md`, `README.md`, `NUMBERS.md`, created
  `src/sie_agent/report.py` (`format_case`, `summarize`, `render_markdown`,
  `generate_audit_report`) and `tests/test_report.py` (9 new tests, 46 total).
  Verified: NB07 executed for real via WSL2 producing a 30-case audit report, full test
  suite green, AIP's own suite re-confirmed green in the shared venv, pre-commit hook
  and ruff clean. This completes all 5 phases of SIE's own series.
- **Next**: stage and commit the above, show the file list, stop for approval —
  same pattern as every stage in this program.
- Committed (`b21162e`) and pushed. This is SIE's last commit as of 2026-12-10 — this
  engine's full 5-phase series is complete and nothing further has changed since.
  AIP and AEE have independently also completed their own full phase sequences by this
  date (see each repo's own `plan.md`/`SESSION_LOG.md`) — all three repos in this
  program are at the same "charter complete" milestone. The one remaining open item
  across the whole program is AIP's own RAG corpus review (`asset-intelligence-platform/plan.md`
  §6), unrelated to SIE specifically.
- **README's LLM-reachability claim re-scoped (2026-12-13).** Phase 4's description said
  *"No local LLM endpoint was reachable on this machine"* — true and carefully checked
  when written, but no longer true as a present-tense statement: a local `mistral`
  endpoint now runs on the primary workstation (reached from WSL2 on port 11435), and
  AEE's own agent produced 95/95 genuine model responses through it. The fallback
  statement about **this** engine's recorded results is still accurate, since these phases
  have not been re-run against it — so the claim was re-scoped to the runs it describes
  rather than deleted. Deleting it would have implied the narratives were model-generated;
  dropping the fallback label would have been worse. `plan.md` §12.
- **Phases 4-5 re-run against a live LLM (2026-12-13).** The repo owner asked for the open
  item above, so it was done. A gitignored `.env` points at `mistral` on
  `http://localhost:11435/v1` (not the module default `llama3.1:8b`, which isn't pulled
  here, and not 11434, which the Windows Ollama holds and WSL2 can't reach). One real code
  change: `nb07` probed for an endpoint and then passed `dry_run=True` *unconditionally* —
  a reasonable call when nothing was reachable, but one that would have ignored a live model
  forever; it now follows its own probe. **33/33 genuine narratives, 0 fallbacks**, both
  gates passed, `mistral` 100% on GPU. The more interesting result is what didn't change:
  all three aggregate caveat counts came back identical (10/30, 3/30, 10/30) and the report
  is the same 286 lines — every finding derives from Phase 1-3 evidence, never from the
  narrative, so the narrative was always decorative to the conclusions. Two things this did
  *not* fix are recorded in `docs/LIMITATIONS.md` rather than glossed over: `grounded` is a
  mention check, not an entailment check, so it still has never caught a real hallucination
  and largely cannot; and the committed report carries no narrative text in either mode,
  pointing instead at a gitignored JSON. `plan.md` §13.
- **Narratives embedded in the audit report, and a probe bug found doing it
  (2026-12-13).** The repo owner asked for the design question above, so the real
  narratives are now embedded in full as blockquotes under each case's evidence; the report
  went from a 16,187-char pointer version to **38,871 chars with 30 embedded narratives**.
  The fallback branch still doesn't embed its text — that "narrative" is the rendered
  prompt, templated from the evidence printed right above it, so the original reasoning
  still holds. Two tests pin both directions, and one existing assertion was corrected
  where it matched a trailing period that moved. **The first regeneration came back
  `reachable: False` from a healthy endpoint** — `nb07`'s probe used `timeout=5`, fine for
  a TCP connect but nowhere near a cold model load, so it couldn't tell "no endpoint" from
  "model loading" and silently degraded the whole 30-case run. Raised to 180s. That also
  corrects the previous entry's implied claim: its 33/33 was real, but it only reached the
  model because an earlier manual test had left `mistral` warm — the probe was already
  broken then and the warm model hid it. `plan.md` §14.
- **A standing rule contradicted this repo's own deliverable (2026-12-22).** Checking the
  three projects turned up `CLAUDE.md` standing rule 12 still asserting that **no** local LLM
  endpoint is reachable and that every `narrate()` call had returned `"fallback"`. Both
  stopped being true on 2026-12-13 — 33/33 genuine narratives — and the committed
  `05_reporting/sample_audit_report.md` two directories away says
  `| Narratives generated by a live LLM | 30 |`. A session reading rule 12 would not have
  bothered probing and would have shipped fallbacks believing that was right. `LIMITATIONS.md`
  *was* fixed that day; the brief an agent reads first was missed — correcting one document is
  not correcting the repo. Rule 12 rewritten around the real figures with its
  check-the-`source`-field discipline kept verbatim; new rule 16 records the owner's
  on-demand GPU policy. `plan.md` §15.
- **Next**: nothing pending in this repo.
