# 00_charter

Problem framing for sensor-integrity-engine: which instruments are in scope, which
downstream decisions depend on them, and what "contaminated decision" means for phase 3.
This is P0 — decisions and scope only, no implementation code yet. See `plan.md` and
`docs/adr/001-synthetic-fault-injection.md` for the record of how the dataset decision
was made.

## The problem this engine exists to catch

Every model in this series' other two projects — Asset Intelligence Platform's failure
predictions, Asset Economics Engine's capital allocation — assumes the sensor readings
feeding it are telling the truth. AIP's own `aip_decision_lineage_v1` contract (see
`docs/series/SERIES.md`) makes this assumption explicit rather than hiding it: every
decision it emits carries a `sensor_trust` field fixed to the literal string
`"unaudited"` — AIP deliberately does not claim to know whether its own inputs were
trustworthy, because computing that is a different, harder problem than prediction. This
engine is where that problem gets solved. **Which instruments are in scope**: the
vibration, process, and sensor-fault-relevant channels documented for this engine's two
locked datasets (below) — not a general audit of arbitrary instrumentation. **Which
decisions depend on them**: any downstream classification/prediction that consumes a
sensor stream as a feature — demonstrated here on this engine's own baseline models
(phases 1-2), with AIP's/AEE's actual decision outputs as an optional, file-only input
this engine *may* trace contamination back to (never a code dependency on either repo).

## What "contaminated decision" means for phase 3 (locked definition)

A downstream decision is **contaminated** by a sensor fault to the degree that the
decision would have come out differently had the sensor been reporting truthfully. This
is a counterfactual, not just "was there a fault at all": `03_decision_contamination`
must measure it by (a) running the same downstream decision logic against a known-clean
signal and (b) running it again against the same signal with a specific, labelled,
synthetic fault injected (drift, dropout, stuck-at, cross-talk — exact taxonomy decided
in `01_instrument_health`), then reporting how much and in which direction the decision
output moved. A sensor fault that never changes any downstream decision is a real fault
with zero decision-contamination — both facts matter and must be reported separately,
not collapsed into one "fault detected" flag.

## Dataset scope (locked)

Two datasets, used for different, complementary parts of this engine's scope:

- **Tennessee Eastman Process** (Rieth et al. simulation, Harvard Dataverse DOI
  `10.7910/DVN/6C3JR1`) — 52 variables (41 XMEAS measured + 11 XMV manipulated), 500 runs
  across 21 operating conditions, 25h/48h duration, fault onset at 1h/8h. **Its documented
  20-fault taxonomy contains no native sensor/instrument-fault class** (IDV1-7 step,
  IDV8-12 random-variation, IDV13 slow-drift-kinetics, IDV14/15/21 sticking-valve/
  actuator, IDV16-20 undocumented "Unknown"). This single confirmed fact *is* this
  engine's foundational decision — see
  `docs/adr/001-synthetic-fault-injection.md`: instrument faults for every phase of this
  engine are synthetically injected on top of TEP's clean simulated signals, never
  assumed to exist natively in any run.
- **3W** (Petrobras real-world well-monitoring benchmark, CC BY 4.0 data / Apache 2.0
  code) — real-world sensor time series with labelled undesirable-event classes, used
  for real-data validation once `01_instrument_health`/`02_disambiguation` need it.
  **Not yet audited for whether its own event taxonomy includes anything resembling an
  instrument/sensor fault class** (unlike TEP, this was not checked at Stage 0) — don't
  assume either way; verify against 3W's own documentation before `02_disambiguation`
  relies on it for process-fault-vs-instrument-fault separation, and record the finding
  in `docs/DATA.md` when checked.

No proprietary plant data. No dataset here was dropped from a larger candidate list on
licensing grounds — both were verified clean (commercial use permitted) at the primary
source before being locked in.

## What this charter does not yet decide

The exact synthetic-fault taxonomy and injection parameters (`01_instrument_health`), the
disambiguation method (`02_disambiguation`), and the agent-investigator's evidence
structure (`04_agent_investigator`) are each that phase's own decision when it starts —
not pre-decided here, consistent with this program's rule against deciding more than one
phase ahead of what's executed.
