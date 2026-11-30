# ADR-001: Instrument faults are synthetically injected, never assumed native

- **Status:** Accepted
- **Date:** 2026-11-30
- **Deciders:** Sumedh Bhalerao

## Context

This engine's whole purpose is auditing whether sensor readings can be trusted — which
requires *labelled* instrument-fault examples to build and validate against (drift,
dropout, stuck-at, cross-talk, etc.). An early design question ("Design Problem A" in
this program's working notes) was whether Tennessee Eastman Process (TEP) data —
locked into this engine's dataset ledger for its clean, well-characterized multivariate
process signal — already contains native sensor-fault examples to use directly, or
whether they must be synthetically injected.

A Stage 0 audit (2026-11-30) checked TEP's documented fault taxonomy directly rather than
assuming either answer. TEP (Rieth et al. simulation, Harvard Dataverse DOI
`10.7910/DVN/6C3JR1`; 52 variables, 500 runs × 21 conditions, 25h/48h, fault onset
1h/8h — structure confirmed exactly) ships 20 documented fault types: IDV1-7 are step
changes, IDV8-12 are random-variation faults, IDV13 is slow-drift kinetics, IDV14/15/21
are sticking-valve/actuator faults, and IDV16-20 are undocumented "Unknown" faults. **None
of these 20 is a sensor/instrument-fault class** — every one is a process or actuator
fault. This settles Design Problem A by evidence, not argument: there is nothing native
in TEP to repurpose as a labelled instrument fault.

## Options considered

1. **Treat one of TEP's existing fault classes (e.g. IDV16-20's undocumented "Unknown"
   faults) as a stand-in for an instrument fault.** Rejected — these are undocumented by
   the dataset's own authors, and asserting they represent sensor faults specifically
   would be an unverifiable claim this program's evidence standard doesn't allow.
2. **Synthetically inject instrument faults on top of TEP's clean (fault-free, IDV0) runs.**
   The exact taxonomy (drift rate, dropout duration/pattern, stuck-at behavior, cross-talk
   model) is `01_instrument_health`'s own decision, not pre-decided here — but the
   *necessity* of synthetic injection, as opposed to finding faults natively, is settled
   now because it depends only on the confirmed absence above, not on any later design
   choice.

## Decision

Synthetic fault injection (option 2) — necessary, not merely preferred, because TEP
genuinely contains no sensor-fault ground truth to use instead. Every instrument-fault
label this engine ever trains or evaluates against, for as long as TEP is the dataset in
use, is synthetic by construction and must be documented as such everywhere a result is
reported — never implied to be a naturally-occurring fault example.

## Consequences

- `01_instrument_health` must design and document its injection method explicitly (this
  ADR settles *that* injection is needed, not *how*) — including how injected fault
  parameters map to real-world sensor failure modes, since the validity of every later
  result depends on that mapping being defensible, not just mechanically convenient.
- Any claim this engine makes about "detecting sensor faults" on TEP is, by construction,
  a claim about detecting *this engine's own injected* faults — a necessary and
  documented limitation (see `docs/LIMITATIONS.md`), not a gap to paper over.
- 3W (this engine's second dataset) has not been checked the same way — see
  `docs/DATA.md`. If 3W turns out to have a native instrument-fault-relevant class, that
  would be a genuinely different, stronger validation path than TEP's injected faults,
  worth its own follow-up ADR when `02_disambiguation` actually checks.

## Addendum (2026-11-30): 3W checked, same situation as TEP

Checked at the start of `02_disambiguation`, per this ADR's own standing requirement.
Verified via 3W's primary source (`github.com/petrobras/3W`'s own `dataset/dataset.ini`,
not guessed): 3W's event taxonomy has exactly 10 classes (0=Normal, 1=Abrupt Increase of
BSW, 2=Spurious Closure of DHSV, 3=Severe Slugging, 4=Flow Instability, 5=Rapid
Productivity Loss, 6=Quick Restriction in PCK, 7=Scaling in PCK, 8=Hydrate in Production
Line, 9=Hydrate in Service Line) — **none is a sensor/instrument fault**. Same situation
as TEP, confirmed rather than assumed either way. This resolves the open question above:
3W does **not** offer a stronger real-world instrument-fault validation path than TEP's
injected faults do. Every instrument fault this engine works with, on either dataset,
remains synthetic by construction — this ADR's original decision is unchanged, just now
confirmed across both datasets in the ledger, not just one. See `docs/DATA.md` for the
updated dataset record and `plan.md` §8 for how this fed into Phase 2's actual dataset
choice (TEP's own real process faults, not 3W, as the process-fault side of
`02_disambiguation`'s evaluation).
