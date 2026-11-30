# docs/DATA.md — dataset provenance

`data/` is git-ignored. Nothing here is ever committed as a data file — download/loading
code only, when that's written. Two datasets are locked into this engine's ledger, for
different, complementary roles.

Licenses are recorded exactly as the **primary source** states them, as of the date
checked — never upgraded to a cleaner-sounding label, and never taken from a mirror as
authority on terms.

## Tennessee Eastman Process (Rieth et al. simulation)

- Primary source: Harvard Dataverse, DOI `10.7910/DVN/6C3JR1`.
- **License, as literally stated by the source**: a public-domain dedication via the
  record's terms-of-use text ("copy, modify, distribute... without asking permission"),
  not a literal "CC0" tag on the record itself. Record this distinction precisely, same
  as C-MAPSS/IMS in AIP's `docs/DATA.md` — don't upgrade it to a cleaner-sounding string
  than the source actually uses.
- Date checked: 2026-11-30.
- Structure: 52 variables (41 XMEAS measured + 11 XMV manipulated), 500 runs across 21
  operating conditions, 25h/48h duration, fault onset at 1h/8h — confirmed exactly.
- **Fault taxonomy: 20 documented types, none a sensor/instrument fault.** IDV1-7 step
  changes, IDV8-12 random-variation, IDV13 slow-drift kinetics, IDV14/15/21
  sticking-valve/actuator, IDV16-20 undocumented "Unknown." This is this engine's
  foundational dataset finding — see `docs/adr/001-synthetic-fault-injection.md`.
- **File access, verified via the Dataverse metadata API** (not guessed):
  `https://dataverse.harvard.edu/api/datasets/:persistentId/?persistentId=doi:10.7910/DVN/6C3JR1`.
  Four files, all `.RData` (R binary — read in Python via `pyreadr`, no R needed),
  all unrestricted: `TEP_FaultFree_Training.RData` (24.7MB, file id `3031241`),
  `TEP_FaultFree_Testing.RData` (47.3MB, id `3031240`), `TEP_Faulty_Training.RData`
  (494MB, id `3031242`), `TEP_Faulty_Testing.RData` (837MB, id `3031243`). Direct
  download: `https://dataverse.harvard.edu/api/access/datafile/<id>`. **Phase 1
  (`01_instrument_health`) downloads the two FaultFree files** (~72MB) —
  instrument faults are injected on top of clean signal. **Phase 2
  (`02_disambiguation`) adds `TEP_Faulty_Testing.RData`** (837MB, real IDV1-20
  process faults, used as the process-fault side of the disambiguation — see
  `docs/adr/004-disambiguation-method.md`). `TEP_Faulty_Training.RData` is not
  used: its documented fault onset (~1h, sample 20) is too early for the detectors'
  baseline window; Testing's onset (~8h, sample 160) comfortably covers it.
- **Phase 3 (`03_decision_contamination`) adds no new dataset or download.** Reuses
  FaultFree Training + Faulty Testing (already downloaded), simulation runs 2-11, to train
  a decision-contamination baseline classifier (`docs/adr/005-decision-contamination-method.md`),
  and reuses run 1's existing fixtures (`injection_fixtures.json`, `process_fault_fixtures.json`)
  for the contamination evaluation itself — run 1 is deliberately excluded from training, so
  the same fixtures serve as a clean, held-out evaluation set.
- **Phase 4 (`04_agent_investigator`) adds no new dataset or download either.** Reads
  Phases 1-3's own real evaluation outputs (`health_check_eval.json`,
  `disambiguation_eval.json`, `contamination_eval.json`, all already in `data/processed/`)
  to assemble the investigation agent's evidence — see
  `docs/adr/006-agent-evidence-structure.md`.

## 3W (Petrobras real-world well-monitoring benchmark)

- Primary source: github.com/petrobras/3W.
- **License, as literally stated by the source**: data CC BY 4.0, code Apache 2.0 —
  dual-licensed, recorded separately on purpose since they're not the same license.
- Date checked: 2026-11-30. Structure confirmed exactly as expected (real-world
  well-sensor time series with labelled undesirable-event classes) — no discrepancy found
  at Stage 0.
- **Instrument/sensor-fault relevance: checked at the start of `02_disambiguation`
  (2026-11-30), per this section's own standing requirement — resolved, not left
  open.** Verified via 3W's own `dataset/dataset.ini` (not guessed): 10 event classes
  (0=Normal, 1=Abrupt Increase of BSW, 2=Spurious Closure of DHSV, 3=Severe Slugging,
  4=Flow Instability, 5=Rapid Productivity Loss, 6=Quick Restriction in PCK, 7=Scaling
  in PCK, 8=Hydrate in Production Line, 9=Hydrate in Service Line) — **none is a
  sensor/instrument fault**, same situation as TEP. 3W does not offer a stronger
  real-world instrument-fault validation path than TEP's injected faults do — see
  `docs/adr/001-synthetic-fault-injection.md`'s addendum. 3W stays in the locked
  ledger (verified clean, commercial use permitted) but isn't needed for
  `02_disambiguation`'s actual evaluation, which uses TEP's own real process faults
  instead.

## No datasets dropped from this engine's registry

No dataset has been removed from SIE's ledger on licensing grounds — both TEP and 3W were
verified clean (commercial use permitted) at the primary source before being locked in.
