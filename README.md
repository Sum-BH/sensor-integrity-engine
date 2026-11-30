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

**Phase 1 (`01_instrument_health`) and Phase 2 (`02_disambiguation`) complete.** Phase 1:
five synthetic instrument-fault types (bias, drift, stuck-at, dropout, noise increase)
implemented and run against real TEP process data. Three detectors (bias, stuck-at,
dropout) generalize cleanly to real data; two (drift, noise increase) carry a documented
real-data caveat. Phase 2: disambiguates sensor faults from real process faults by
counting how many channels show a concurrent anomaly — one channel reads as an
instrument fault, several reads as a process fault — verified against 5 real TEP process
faults (IDV1/4/8/13/19) and real instrument-fault fixtures, with one documented
exception (`noise_increase` isn't visible to this method). See
[docs/LIMITATIONS.md](docs/LIMITATIONS.md), [ADR-003](docs/adr/003-instrument-fault-taxonomy.md),
[ADR-004](docs/adr/004-disambiguation-method.md). Measured figures:
[NUMBERS.md](NUMBERS.md). `03_decision_contamination` onward have not started.

## License

MIT — see [LICENSE](LICENSE).
