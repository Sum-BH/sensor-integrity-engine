# plan.md — Sensor Integrity Engine

Authoritative, numbered log of what's been decided, built, and measured. Negative results
and open items belong here, not swept away.

## §1 — Program context

SIE is one of three independent, standalone repos (AIP / AEE / SIE) that share a single
argument: AIP predicts asset failure, AEE prices the maintenance decision under a fixed
budget, SIE (this repo) audits whether the sensor readings both depend on can be trusted
at all. Zero code coupling between the three — see `docs/series/SERIES.md`. This file
tracks SIE's own decisions only.

## §2 — P0 charter (2026-11-30)

Problem framing, dataset scope, and the "contaminated decision" definition written into
`00_charter/README.md`. This is scoping work, not implementation — `01_instrument_health`
through `05_reporting` remain unstarted. Consistent with this program's W2 rule (never
decide/build more than one phase ahead of what's actually executed), no phase-1+ code was
written in this pass.

## §3 — Stage 0 audit findings adopted for SIE

A Stage 0 audit (2026-11-30, see `O:\my_workspace\projects\AUDIT_2026-11-30.md`) found two
items specific to this repo, both resolved in this P0 pass:

1. **Design Problem A resolved by evidence**: TEP's documented 20-fault taxonomy was
   checked directly and contains no sensor/instrument-fault class (IDV1-7 step, IDV8-12
   random-variation, IDV13 drift, IDV14/15/21 valve/actuator, IDV16-20 undocumented
   "Unknown"). This settles — not merely argues — that synthetic fault injection is
   necessary for every phase of this engine that uses TEP, not just preferred. Written up
   in `docs/adr/001-synthetic-fault-injection.md`.
2. **`langchain-ollama>=0.1` was pinned directly in `pyproject.toml`'s `dependencies`**,
   the same confirmed provider-abstraction violation found in AEE's `pyproject.toml` the
   same day — removed. Decision recorded in `docs/adr/007-llm-provider-abstraction.md`
   (numbered 007 to match the reference `.env.example` already made to it before this ADR
   existed). `langgraph` stays (transitive `langchain-core` pull is not a provider-
   specific client, per the same reasoning applied to AIP and AEE).

## §4 — 3W's instrument-fault relevance flagged, not yet checked

Unlike TEP, 3W was not checked at Stage 0 for whether its own event taxonomy includes
anything resembling a sensor/instrument fault. Flagged in `docs/DATA.md` and
`docs/LIMITATIONS.md` as genuinely unverified (not assumed clean or assumed absent) —
check when `02_disambiguation` actually needs the answer, and write a follow-up ADR if
the finding changes any design decision (e.g. if 3W offers a real-world, non-synthetic
validation path TEP can't).

## §5 — Environment state, honestly (2026-11-30)

No dependency has been installed into the shared `aip_aee_sie_venv` for this repo yet, and
there is no installable package (`01_instrument_health` hasn't started). This section
exists so a future session doesn't assume a tested environment that was never actually
built — see `CLAUDE.md`'s Environment section for the same point stated as a standing
rule. The pending `start.ps1` fix (exporting `UV_PROJECT_ENVIRONMENT`, made earlier in the
program alongside AIP's and AEE's identical fix but never committed here until this P0
pass) is included in this pass's commit.

## §6 — Not yet decided

Everything phase-1-and-later: the exact synthetic-fault taxonomy and injection parameters
(`01_instrument_health`), the disambiguation method separating sensor fault from real
process/asset fault (`02_disambiguation`), the decision-contamination measurement
mechanics beyond the charter's locked definition (`03_decision_contamination`), and the
agent-investigator's evidence structure (`04_agent_investigator`). Each gets its own
decision — and likely its own ADR — when that phase actually starts, not pre-decided here.
