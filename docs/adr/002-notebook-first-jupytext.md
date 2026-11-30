# ADR-002: Notebook-first development with jupytext pairing

- **Status:** Accepted
- **Date:** 2026-11-30
- **Deciders:** Sumedh Bhalerao

## Context

SIE's Phase 1 is the first phase in this repo to write any real code.
Asset Intelligence Platform already settled this exact question for itself
(`asset-intelligence-platform/docs/adr/002-notebook-first-jupytext.md`):
the author works fastest in notebooks, and pure-`.ipynb` workflows have
known failure modes (unreviewable git diffs, merge conflicts, silent code
drift). SIE had no equivalent decision recorded yet. Asked directly rather
than assumed: adopt the same convention, for consistency across the
series' portfolio story, or go straight to plain Python modules.

## Options considered

1. **Module-first, no notebooks.** Simpler tooling, fewer moving parts
   (no `.py`/`.ipynb` pairing to keep in sync). Breaks the pattern the
   rest of this series shares, and fights the author's actual working
   style, which is exactly why AIP rejected this option for itself too.
2. **Notebook-first with jupytext pairing (chosen).** Author in notebooks;
   jupytext auto-maintains a `py:percent` twin as the reviewable git
   source. Same mechanics as AIP's ADR-002, independently adopted here —
   not shared code (`docs/series/SERIES.md`'s zero-coupling rule), the
   same convention chosen twice for the same reasons.

## Decision

Adopt option 2. Conventions, adapted to SIE's own layout (phase folders
are the repo's top-level structure, not nested under a separate
`notebooks/` tree the way AIP's are): notebooks live at
`0N_phase_name/nbNN_topic.py`, `jupytext.toml` pairs `ipynb <-> py:percent`
at the repo root, `make nb-exec PHASE=<folder>` must run a phase's
notebook chain end-to-end with zero errors before that phase is
considered done. `.ipynb` files stay gitignored; the `.py` twin is the
source of truth.

## Consequences

- Same tradeoffs AIP already accepted for itself: reviewable git history,
  but two artifacts per notebook to keep in sync (`make nb-sync`).
- `sie_core`'s own modules (not the notebooks) are the actual conversion
  target/answer key once a notebook's logic is stable — same relationship
  as AIP's notebooks to its own modules.
