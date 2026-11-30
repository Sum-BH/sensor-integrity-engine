# ADR-003: Instrument-fault taxonomy, injection method, and detection method

- **Status:** Accepted
- **Date:** 2026-11-30
- **Deciders:** Sumedh Bhalerao

## Context

ADR-001 settled *that* instrument faults must be synthetically injected on
TEP (it has no native sensor-fault class) but explicitly left *which*
faults and *how* to `01_instrument_health`'s own decision. Two of this
repo's own earlier docs gave slightly different example lists —
`README.md`'s phase table says "drift, dropout, noise floor, calibration
drift"; `ADR-001`'s consequences section says "drift, dropout, stuck-at
behavior, cross-talk." Neither was a real decision yet, just illustrative
prose. This ADR makes the real decision.

## Options considered

1. **Include cross-talk in Phase 1.** It's in ADR-001's example list.
   Rejected for this phase: cross-talk (one sensor's reading bleeding into
   another) is inherently a multi-sensor correlation question, which is
   `02_disambiguation`'s territory, not a single-sensor health check. A
   Phase 1 implementation would either fake a simplified single-sensor
   stand-in (misrepresenting the fault) or scope-creep into Phase 2's job.
2. **Five single-sensor fault types, each independently injectable: bias,
   drift, stuck-at, dropout, noise increase (chosen).** Covers both
   example lists' real intent (bias/drift/noise-increase/calibration-drift
   are all variations on "the sensor's statistics changed"; stuck-at and
   dropout are both "the sensor stopped updating, differently"), stays
   within one sensor's own time series, defers cross-talk explicitly.

## Decision

Five fault types (`sie_core/injection.py`, `sie_core/health.py`):

| Fault | Injection | Detection |
|---|---|---|
| Bias | Constant additive offset, k·σ of pre-onset baseline | Rolling-window mean z-score vs. a trailing baseline window |
| Drift | Linearly growing offset from onset (distinct from Bias's instant step) | Rolling-window linear-regression slope vs. baseline noise |
| Stuck-at | Value freezes to its value-at-onset (zero variance after) | Rolling-window variance far below the baseline window's variance |
| Dropout | A contiguous span of samples marked missing | Direct missing/NaN check against the expected sample index |
| Noise increase | Added Gaussian noise, raising variance by a factor from onset | Rolling-window variance-ratio vs. a trailing baseline window |

Detection methodology deliberately mirrors AIP's own drift-monitoring
evaluation pattern (`asset-intelligence-platform/notebooks/phase5/
nb27_drift_monitoring.py`) — false-positive rate on stationary data,
detection rate and latency on injected faults — independently implemented,
zero code coupling (`docs/series/SERIES.md`).

## A real finding this decision had to account for, not just a design choice

Default thresholds were first tuned against synthetic iid Gaussian test
signals (0% false positives, 100% detection, all five fault types — see
`tests/test_injection_and_health.py`). Running the same detectors against
**real** TEP process variables (NB01/NB02) found that three detectors
(bias, stuck-at, dropout) generalize cleanly — 0% false positives on five
real channels — but **drift and noise-increase do not**: real TEP process
variables carry genuine control-loop dynamics (setpoint tracking, startup
transients) even in "fault-free" runs, which a fixed early-run baseline
comparison cannot distinguish from an actual fault. Tried a sliding
baseline and a per-channel self-calibrated threshold during development;
both still false-positived on some real channels, because the
non-stationarity is in the process itself, not an artifact of one
particular threshold or window choice.

**Decision on how to report this**: not papered over, and not used to
block the phase. NB02 gates confidently on the three robust detectors and
*reports, without gating,* the real false-positive rate for drift and
noise-increase — both still reliably detect their own injected fault
(100% on real channels), they just also fire on some real channels'
natural variation. See `docs/LIMITATIONS.md` for the standing caveat this
creates for any future claim this engine makes using those two detectors.

## Consequences

- Any "instrument fault detected" claim using `drift` or `noise_increase`
  on real (not synthetic) data must be read with this limitation in mind
  — it may be a real natural process shift, not a sensor fault. A future
  phase could address this with a smarter test (e.g. a model of expected
  process dynamics to subtract before testing, or per-channel-family
  calibration) — not attempted here; scope for `02_disambiguation` or a
  revisit of this ADR, not invented speculatively now.
- `bias`, `stuck_at`, and `dropout` are the three detectors this engine
  can currently stand behind on real data without a caveat.
- Cross-talk remains unimplemented, tracked as `02_disambiguation`'s
  responsibility, not quietly dropped.

## Addendum (2026-11-30): cross-talk's disposition, resolved

`00_charter/README.md`'s original P0 text (written before this ADR existed) listed
"drift, dropout, stuck-at, cross-talk" as `03_decision_contamination`'s expected fault
taxonomy. This ADR's own decision (above) settled the real taxonomy as five single-sensor
types with no cross-talk injector — cross-talk was deferred to `02_disambiguation`, not
dropped. It landed there not as a sixth injectable fault type but as a different
mechanism entirely: `02_disambiguation`'s concurrent-anomaly-count method (ADR-004) tests
exactly the cross-channel correlation question cross-talk was meant to probe, without
needing its own injector. `03_decision_contamination` (ADR-005) uses the same five types
this ADR decided, not "cross-talk" — the charter's original wording is superseded by this
ADR and ADR-004 together, not still open.
