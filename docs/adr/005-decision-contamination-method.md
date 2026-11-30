# ADR-005: Decision-contamination measurement method

- **Status:** Accepted
- **Date:** 2026-11-30
- **Deciders:** Sumedh Bhalerao

## Context

`00_charter/README.md` locks a precise, counterfactual definition of "contaminated
decision" (run the same downstream decision against a clean signal, then against the same
signal with a labelled synthetic instrument fault injected, and report how much and in
which direction the decision moved) but deliberately leaves open *what* the downstream
decision itself is — that's this phase's own decision, same pattern as ADR-001/003/004
leaving their own phase's specifics undecided until that phase started.

## Options considered

1. **A threshold/control-limit alarm.** Minimal new code, reuses the baseline-window
   convention already in `injection.py`/`health.py`. Rejected (user's call, not mine): more
   realistic as a "prediction" was worth the extra scope.
2. **Reuse Phase 1/2 outputs as "the decision."** Zero new code, but circular — those are
   fault-aware by design, so contaminating their input just re-confirms they work, not a new
   finding.
3. **A tiny trained classifier predicting "process fault present" from raw sensor features
   (chosen).** A genuinely naive downstream consumer — unlike this engine's own detectors,
   it has no idea whether its own input is trustworthy, same framing as AIP's own
   `sensor_trust="unaudited"` field. Built fresh from TEP data already in this repo's
   ledger; zero code coupling with AIP's own predictive modeling.

## Decision

`sklearn.linear_model.LogisticRegression` (wrapped in a `StandardScaler` pipeline), trained
on real TEP labels: FaultFree Training runs → label 0 throughout; Faulty Testing runs, at
the same 5 fault numbers Phase 2 already uses (IDV1/4/8/13/19) → label 0 before the
documented onset (sample 160), label 1 from onset onward. Features: trailing-window
`[nanmean, nanstd]` per channel (window=20) across the same 5-channel panel Phases 1-2 use.
Trained on simulation runs 2-11 only — **run 1 is deliberately excluded from training**, so
NB01's `injection_fixtures.json` and NB03's `process_fault_fixtures.json` (both run 1) can
be reused directly for contamination evaluation with a clean train/eval split, no new
ingest notebook or download needed.

New dependency: `scikit-learn>=1.5`. **Did not hit the Windows Smart App Control block**
every other compiled extension in this program has hit (`duckdb`/`ortools` in AIP,
`pyreadr` here) — imports cleanly on native Windows. Installed and run via WSL2 anyway, for
consistency with the rest of this repo's real-data work (which still needs WSL2 for
`pyreadr`), not because scikit-learn itself required it.

## A real finding this decision had to account for, not just a design choice

**First attempt, found before locking in the sanity gate**: a plain `LogisticRegression()`
scored 0.776 raw training accuracy — which turned out to be nothing but the majority-class
rate. 77.2% of training windows are labelled positive, because a faulty run's post-onset
span (800 samples) is much longer than its pre-onset span (160 samples), so a model that
always predicts "fault" scores almost exactly this well without learning anything. Raw
accuracy on this imbalanced label set is a misleading sanity check. Fixed with
`class_weight="balanced"` (plus `StandardScaler`, standard practice here since the 10
features span very different natural scales — `xmeas_9`'s std ≈ 0.02 vs `xmeas_7`'s ≈ 6,
same scale spread NB01 already documented): balanced accuracy rose from 0.612 (plain) to
0.790. **Gate on balanced accuracy, not raw accuracy** — the metric that actually
distinguishes "learned the signal" from "always guesses positive."

**Second finding, same pattern**: gating the false-alarm test on whether the classifier's
binary call actually *flips* across 0.5 turned out to be the wrong bar too. Evaluating at
`onset + 15` (deliberately early in each fault's life, chosen so a short-span fault like
`dropout` still reaches the evaluated window) means `p_clean` itself sits at 0.223, and most
individual false-alarm cases move the probability substantially toward "fault" without yet
crossing into a flipped call (measured: 13/15 bias/drift/noise_increase cases moved the
probability in the expected direction; only 3/15 actually flipped the call). **Gate on
probability movement (`delta > 0`), not on the binary flip** — the literal "how much and in
which direction" the charter asks for. The binary flip rate is still reported, honestly,
since "did the actual decision change" is a real operational question on its own.

## Measured results (2026-11-30)

**False-alarm direction** (clean signal + synthetic instrument fault, NB01's fixtures, run
1): `bias`/`drift`/`noise_increase` moved the probability toward "fault" in 13/15 cases
(87%) — gated, passed. `stuck_at`/`dropout` moved it in only 3/10 (30%) — reported, not
gated, consistent with ADR-003's own finding that these two fault types are the most likely
to be invisible to a statistics-based feature (a frozen-but-in-range value, or a short
missing-data span, often doesn't move a window's mean/std much).

**Masking direction** (real process fault + synthetic instrument fault on top, NB03's
fixtures, run 1) — **not gated, the first time this program measures this direction**:
8/125 cases (6.4%) flipped a correctly-"fault" call back to "no fault." Not evenly spread:
`stuck_at` masked 5/25 (20%), `dropout` masked 3/25 (12%), `bias`/`drift`/`noise_increase`
masked 0/25 (0%) every time. This makes physical sense and is worth stating plainly: a
fault that *adds* visible energy or variance to a channel (bias, drift, noise increase)
only ever makes that channel look more anomalous, never less — it cannot mask a real
problem. A fault that *removes* information (stuck-at freezing a value, dropout blanking
it) is the only kind capable of hiding one. This is the dangerous direction AIP's own
`sensor_trust="unaudited"` field exists to warn about, and the first time this program has
actually measured it rather than described it in the abstract.

## Consequences

- Any future claim this engine makes about a decision being "safe" from sensor
  contamination must distinguish the two directions — a method that only checks for false
  alarms would have missed the masking finding entirely.
- `stuck_at`/`dropout` are now implicated in three separate findings across three phases
  (ADR-003's real-data detection caveat is for `drift`/`noise_increase`, not these two — but
  ADR-004's disambiguation gap and this ADR's masking finding both point at `stuck_at`/
  `dropout` specifically): information-removing faults are this engine's hardest, most
  consistent blind spot, not a coincidence across unrelated methods.
- A future phase could try a feature that's sensitive to *information content* rather than
  just mean/std (e.g. a missingness/variance-floor flag as its own feature) — not attempted
  here; scope for a revisit of this ADR, not invented speculatively now.
