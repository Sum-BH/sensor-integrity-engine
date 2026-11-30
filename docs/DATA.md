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
  (`01_instrument_health`) downloads only the two FaultFree files** (~72MB) —
  instrument faults are injected on top of clean signal; the two Faulty files
  (TEP's own process faults) belong to `02_disambiguation`, not this phase, and
  aren't downloaded until that phase actually needs them.

## 3W (Petrobras real-world well-monitoring benchmark)

- Primary source: github.com/petrobras/3W.
- **License, as literally stated by the source**: data CC BY 4.0, code Apache 2.0 —
  dual-licensed, recorded separately on purpose since they're not the same license.
- Date checked: 2026-11-30. Structure confirmed exactly as expected (real-world
  well-sensor time series with labelled undesirable-event classes) — no discrepancy found
  at Stage 0.
- **Not yet checked: whether 3W's own event taxonomy includes anything resembling an
  instrument/sensor fault class**, the way TEP's was checked and found to have none. This
  is an open question, not an assumption either way — verify directly against 3W's own
  documentation before `02_disambiguation` relies on it for process-fault-vs-instrument-
  fault separation, and update this section with the finding (and a corresponding ADR if
  the answer changes any design decision) when that phase actually checks.

## No datasets dropped from this engine's registry

No dataset has been removed from SIE's ledger on licensing grounds — both TEP and 3W were
verified clean (commercial use permitted) at the primary source before being locked in.
