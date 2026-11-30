# ADR-004: Sensor-fault vs. process-fault disambiguation method

- **Status:** Accepted
- **Date:** 2026-11-30
- **Deciders:** Sumedh Bhalerao

## Context

`02_disambiguation`'s job is the question this engine's name is actually about:
given an anomaly, is it a sensor/instrument fault or a real process/asset fault?
Phase 1 (ADR-003) built five synthetic instrument-fault types and their detectors.
This phase needs a second, real class of ground truth to disambiguate against —
real process faults — and a concrete method for telling the two apart.

## Dataset: TEP's own real process faults, not 3W

3W was checked first (ADR-001's addendum, this same date): it has no native
instrument-fault class either, so it offers nothing TEP doesn't already for this
specific task. TEP's own `TEP_Faulty_Testing.RData` (real IDV1-20 process faults,
same dataset Phase 1 already uses) became the process-fault side instead — directly
comparable to Phase 1's instrument-fault fixtures, no new data format. Chose
**Testing**, not **Training**: Training's fault onset (~sample 20, documented as
1h) is too early for any of Phase 1's detectors' baseline window; Testing's onset
(~sample 160, documented as 8h) comfortably covers it using the exact same detector
functions unmodified.

## The method, and a real false start it took to get there

**Hypothesis**: a synthetic instrument fault is injected onto one channel in
isolation; a real process fault perturbs the physical process, so multiple
physically coupled channels should move together. Concurrent-anomaly-count across
channels tests exactly that — count how many channels have at least one detector
fire, then classify by the count.

**First attempt used all five of Phase 1's detectors and failed outright** — found
by actually computing it against real data before committing to a design, not
assumed to work. A genuinely clean TEP run and a single-channel bias injection both
counted 4 of 5 channels "anomalous." The cause: `drift` and `noise_increase`'s own
documented real-data false-positive problem (ADR-003) fires often enough across
unrelated channels that it swamps the one-channel-vs-many-channels signal entirely.

**Fixed by using only the three detectors ADR-003 already found robust on real
data** (`bias`, `stuck_at`, `dropout`). Verified against real TEP data (not
assumed): a genuinely clean run counts 0; a single injected instrument fault counts
1; five real process faults (IDV1, 4, 8, 13, 19 — chosen to span the taxonomy's own
documented categories) all count 3-4. A clean, wide gap, not a narrow threshold call.

**Known gap, a direct and explained consequence, not a new problem**: `noise_increase`
doesn't trip any of the three robust detectors, so an instrument fault of that type
counts as 0 — indistinguishable from no fault at all. Verified on real data: this
happened for 3 of 5 tested channels for `noise_increase` specifically (not all 5,
and not any other fault type). This isn't a flaw in the disambiguation method per
se; it's `noise_increase` being the least real-data-robust detector in the first
place (ADR-003), inherited here rather than hidden. `02_disambiguation`'s evaluation
(`02_disambiguation/nb04_disambiguation_and_eval.py`) reports this explicitly and
excludes it from the accuracy gate rather than quietly dropping the test case.

## Decision

`sie_core/disambiguation.py`: `concurrent_anomaly_count()` over the three robust
detectors; `classify(count, process_threshold=2)` → `"none"` / `"instrument"` /
`"process"`. `process_threshold=2` because the real data showed a clean gap
(instrument always 1, process always 3-4), not a narrow margin needing careful
tuning.

## Consequences

- Any disambiguation claim this engine makes about `noise_increase`-type faults
  specifically needs the same qualifier `drift`/`noise_increase` already carry from
  Phase 1 — see `docs/LIMITATIONS.md`.
- This is this engine's first use of cross-channel correlation, which ADR-003
  flagged as `02_disambiguation`'s territory when it deferred cross-talk from
  Phase 1 — this is that follow-through, not a new scope expansion.
- `03_decision_contamination` can build on `classify()`'s output directly (a
  work-order-relevant decision could react differently to "instrument fault" vs
  "process fault") — not implemented here, that phase's own decision when it starts.
