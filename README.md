# sensor-integrity-engine

> Audit the instruments your reliability programme stands on.

Before trusting any anomaly/diagnosis model built on plant sensor data, this engine checks
whether the sensors themselves are telling the truth: drift, dropout, cross-talk, and the
downstream decisions that get contaminated when they don't. Built on public or synthetic
sensor data only — no proprietary plant data.

## Phases

| Phase | Folder | Purpose |
|---|---|---|
| 0 | [00_charter](00_charter) | Problem framing: which instruments, which decisions depend on them |
| 1 | [01_instrument_health](01_instrument_health) | Per-sensor health checks: drift, dropout, noise floor, calibration drift |
| 2 | [02_disambiguation](02_disambiguation) | Disambiguate sensor fault vs. real process/asset fault |
| 3 | [03_decision_contamination](03_decision_contamination) | Quantify how much downstream decisions are contaminated by bad sensor data |
| 4 | [04_agent_investigator](04_agent_investigator) | LangGraph agent that investigates flagged instruments and proposes root cause |
| 5 | [05_reporting](05_reporting) | Audit report generation |

## Stack

Python, NumPy, SciPy, pandas, DuckDB, LangGraph, a local OpenAI-compatible LLM endpoint
(provider is config, never a pinned dependency; see
[ADR-007](docs/adr/007-llm-provider-abstraction.md)).

## Hardware

Fully laptop-portable — no GPU-bound phases. Statistical/signal methods (NumPy/SciPy) and
local LLM agent (Ollama, small quant) both run fine on CPU-only hardware.

## Data

**Tennessee Eastman Process** (Rieth et al. simulation, public-domain dedication) for
both synthetic instrument-fault injection and, via its own real IDV1-20 process faults,
the process-fault side of disambiguation. **3W** (Petrobras, CC BY 4.0 data / Apache 2.0
code) is locked in the dataset ledger but — verified, not assumed — has no
instrument-fault class either, so it isn't used for that specific task. No proprietary
instrumentation data is used or committed. Full provenance: [docs/DATA.md](docs/DATA.md).

## Status

**All 5 phases complete.** Phase 1 (`01_instrument_health`): five synthetic instrument-fault
types (bias, drift, stuck-at, dropout, noise increase) implemented and run against real
TEP process data. Three detectors (bias, stuck-at, dropout) generalize cleanly to real
data; two (drift, noise increase) carry a documented real-data caveat. Phase 2
(`02_disambiguation`): disambiguates sensor faults from real process faults by counting
how many channels show a concurrent anomaly — one channel reads as an instrument fault,
several reads as a process fault — verified against 5 real TEP process faults
(IDV1/4/8/13/19) and real instrument-fault fixtures, with one documented exception
(`noise_increase` isn't visible to this method). Phase 3 (`03_decision_contamination`): a
tiny classifier, naive about sensor trust, is deliberately lied to — measures how much and
in which direction its "process fault present" decision moves when a clean/already-faulty
signal gets an instrument fault injected on top. Found that `bias`/`drift`/`noise_increase`
only ever push the decision toward alarm, never away from it, while `stuck_at`/`dropout`
(the two fault types that *remove* information rather than add noise) can mask a real,
already-occurring process fault from the decision in a meaningful fraction of cases — the
dangerous direction AIP's own `sensor_trust="unaudited"` field exists to warn about. Phase 4
(`04_agent_investigator`): a LangGraph agent gathers Phases 1-3's own real findings for a
flagged channel/fault and synthesizes a grounded root-cause narrative — no approval gate,
since nothing is enacted, only proposed. Both phases were re-run against a live
local LLM on 2026-12-13 (`mistral`, reached from WSL2) — **30/30 genuine model narratives,
zero fallbacks**, replacing an earlier run where no endpoint was reachable and every
narrative was honestly labelled as the rendered evidence prompt instead. The notebooks
probe for an endpoint on every run and follow whatever they find, rather than forcing
either outcome. Each case's narrative is embedded in the committed
report in full, so a reader can see the actual model output rather than a pointer to it.
Worth stating plainly, because it is the more interesting result: **the audit's conclusions
did not change at all** — all three aggregate caveat counts came back identical across a
fallback run and two live runs, because every finding is derived from Phase 1-3's measured
evidence, never from the narrative. The prose in the report is accordingly *not*
reproducible verbatim, which the report itself says; everything the findings rest on is. Phase 5 (`05_reporting`): aggregates all 30 real cases measured so far (25
instrument + 5 real process fault) into one audit report, committed at
[05_reporting/sample_audit_report.md](05_reporting/sample_audit_report.md) — the one
tracked exception to this repo's "data is gitignored and reproducible" rule, since it's
this engine's actual deliverable. See [docs/LIMITATIONS.md](docs/LIMITATIONS.md),
[ADR-003](docs/adr/003-instrument-fault-taxonomy.md),
[ADR-004](docs/adr/004-disambiguation-method.md),
[ADR-005](docs/adr/005-decision-contamination-method.md),
[ADR-006](docs/adr/006-agent-evidence-structure.md). Measured figures:
[NUMBERS.md](NUMBERS.md).

## License

MIT — see [LICENSE](LICENSE).
