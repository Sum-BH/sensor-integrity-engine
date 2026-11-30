# NUMBERS.md — measured platform figures

No claim enters this file without the exact command, commit hash, and device
that produced it. Every row must be labeled by provenance: `synthetic` (proves
a code path, not accuracy) | `public-real` (measured on real public data) |
`not-yet-run`. A metric that comes out exactly `1.0` is treated as suspected
leakage or a trivially easy eval set until proven otherwise, and is reported
as such, not quietly accepted.

| Metric | Value | Dataset | Provenance | Command | Commit | Device |
|---|---|---|---|---|---|---|
| Instrument-fault detection (synthetic iid validation) | bias/drift/stuck_at/dropout/noise_increase: 100% detection, 0% false positives (noise_increase: 2% FP) across 50 trials each | Synthetic iid Gaussian signals | synthetic | `01_instrument_health/nb02_health_checks_and_eval.py` (jupytext --execute) | 81ca6e0 | CPU, WSL2 Ubuntu on desktop |
| Instrument-fault detection (real TEP channels) | bias/stuck_at/dropout: 100% detection, 0% false positives on 5 real channels. drift/noise_increase: 100% detection, but 4/5 and 2/5 false positives respectively — **real limitation, not gated, see `docs/adr/003-instrument-fault-taxonomy.md` and `docs/LIMITATIONS.md`** | TEP FaultFree, simulation run 1, 5 channels (xmeas_1/7/9/13, xmv_3) | public-real | `01_instrument_health/nb01_tep_ingest_and_injection.py` -> `nb02_health_checks_and_eval.py` (jupytext --execute) | 81ca6e0 | CPU, WSL2 Ubuntu on desktop |
| Disambiguation (synthetic validation) | none/instrument/process: 100% classification accuracy across 30 trials each | Synthetic iid Gaussian signals, single- vs. all-channel injected faults | synthetic | `02_disambiguation/nb04_disambiguation_and_eval.py` (jupytext --execute) | d78c839 | CPU, WSL2 Ubuntu on desktop |
| Disambiguation (real TEP data) | Non-`noise_increase` instrument faults: 20/20 correctly classified "instrument". Real process faults (IDV1/4/8/13/19): 5/5 correctly classified "process". Clean signal: correctly classified "none". **`noise_increase` excluded from this gate — invisible to this method on 3 of 5 real channels, see `docs/adr/004-disambiguation-method.md` and `docs/LIMITATIONS.md`** | TEP FaultFree (instrument fixtures) + TEP Faulty Testing (process fixtures), 5 channels | public-real | `02_disambiguation/nb03_tep_faulty_ingest.py` -> `nb04_disambiguation_and_eval.py` (jupytext --execute) | d78c839 | CPU, WSL2 Ubuntu on desktop |
