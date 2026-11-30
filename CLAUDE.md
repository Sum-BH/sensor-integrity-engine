# Sensor Integrity Engine — Agent Brief

> Read this file first, every session. Single source of truth for how to
> work in this repo. Do not modify it without explicit instruction.

---

## What this project is

Audits whether the sensor readings a reliability programme depends on can be trusted at
all, and quantifies how much a downstream decision is contaminated when they can't:

**instrument health → disambiguation → decision contamination → investigate → report**

Built on two public datasets only — no proprietary plant data. SIE is one of three
independent repos in a portfolio series — see `docs/series/SERIES.md`. The full problem
framing, dataset scope, and "contaminated decision" definition are in
`00_charter/README.md`; the one locked foundational decision so far is
`docs/adr/001-synthetic-fault-injection.md`.

---

## Repo layout

```
sensor-integrity-engine/
├── pyproject.toml              # sie_core's own manifest — see Environment
├── jupytext.toml                # notebook<->py:percent pairing (ADR-002)
├── Makefile
├── src/sie_core/                 # package 1 of 2 capped — data/injection/health/disambiguation
├── tests/                        # pytest, synthetic-data gates (real-TEP eval lives in notebooks)
├── 00_charter/                  # problem framing, scope, contamination definition (P0 — done)
├── 01_instrument_health/        # per-sensor health checks — nb01/nb02, DONE (see plan.md §7)
├── 02_disambiguation/           # sensor fault vs. process fault — nb03/nb04, DONE (plan.md §8)
├── 03_decision_contamination/   # quantify downstream decision contamination — nb05, DONE (plan.md §9)
├── 04_agent_investigator/       # LangGraph agent, root-cause investigation — not started
├── 05_reporting/                # audit report generation — not started
├── docs/
│   ├── adr/                     # 001-005, 007; 006 reserved
│   ├── series/                   # SERIES.md, byte-identical across all three repos
│   ├── DATA.md, LIMITATIONS.md
└── scripts/check_vocab.py        # pre-commit hook target, byte-identical across all three repos
```

This is the narrowest repo in the series by design (each project narrower than the last).
`sie_core` is the first of SIE's 2 capped packages (covers Phases 1-3 — all signal/
statistics work, zero LLM dependency); the second (Phase 4/5 agent/reporting code) isn't
scaffolded yet — don't build it ahead of Phase 4 actually starting (see Standing rules).
Notebook numbering is global across phase folders, not per-folder — Phase 2 continues at
`nb03`/`nb04`, Phase 3 at `nb05`, matching AIP's own repo-wide numbering convention (makes
the 10-notebook cap trackable at a glance).

---

## Hardware

Fully laptop-portable — no GPU-bound phase. Statistical/signal methods (NumPy/SciPy) and
the local LLM agent (phase 4, small quant) both run fine CPU-only on either the desktop
or the ASUS TUF A15. No hardware table needed here the way AIP's/AEE's is — nothing in
this engine's planned scope is compute-bound enough to need the desktop's GPU.

**Never hardcode an LLM runtime.** No `langchain-ollama`, no `ollama` import, no
provider-specific client anywhere — see `docs/adr/007-llm-provider-abstraction.md`. All
LLM calls go through either a local OpenAI-compatible endpoint or raw HTTP with a
deterministic fallback (`.env.example`'s `SIE_LLM_*` variables). Model choice is
configuration, never code.

---

## Environment — shared venv, never `uv sync`

This repo shares one venv (`aip_aee_sie_venv/`) with `asset-intelligence-platform` (where
it lives) and `asset-economics-engine`, reached by relative path via `start.ps1`.
**Install with `uv pip install`, never `uv sync`** — `uv sync` would prune the other two
repos' installed packages from the shared environment every time it ran.

```powershell
.\start.ps1
uv pip install -e .            # sie_core
uv pip install --group dev     # pytest, ruff, jupytext, jupyterlab, ipykernel
```

(`make setup` runs this exact sequence.) Installed clean into the shared venv as of
2026-11-30, confirmed no conflicts with AIP's/AEE's packages (AIP's own 60-test suite
re-run green in the same venv right after, re-confirmed again after Phase 2 and again
after Phase 3). `tests/` (25 tests, synthetic-data gates) passes. `scikit-learn` (new in
Phase 3) imports cleanly on native Windows — unlike every other compiled extension in this
program, it did not hit the Smart App Control block; still run via WSL2 for consistency
with the rest of this repo's real-data work, which needs WSL2 for `pyreadr` regardless.

`start.ps1` exports `UV_PROJECT_ENVIRONMENT` before activating the shared venv — without
it, `uv run`/`uv pip install` would silently create a separate `.venv` here instead of
using the shared one (same failure mode documented in AIP's and AEE's `CLAUDE.md`).

---

## Standing rules — never break these

1. **Nothing is done** without: green test run (or an honestly documented reason it
   couldn't run) + updated `plan.md` entry + a measured figure in `NUMBERS.md` once one
   exists to measure. First real figures recorded 2026-11-30 (`01_instrument_health`).
2. **No proprietary data.** TEP and 3W (see `docs/DATA.md`) or synthetic data only.
3. **Generic vocabulary only.** No employer names, no terms from the banned list in
   `scripts/check_vocab.py` anywhere in code, docs, comments, or commit messages. The
   pre-commit hook (`.githooks/pre-commit` → `scripts/check_vocab.py`) enforces this
   automatically.
4. **Scope guardrail: work only on the current phase.** `01_instrument_health`,
   `02_disambiguation`, and `03_decision_contamination` are done (2026-11-30); don't add
   `04_agent_investigator`+ code without an explicit instruction to start that phase — this
   program's W2 rule (never work more than one phase ahead of what's actually been
   executed) applies here exactly as it does in AIP and AEE.
5. **`langchain-ollama` (or any provider-specific LLM client) must never return** to
   `pyproject.toml`'s `dependencies` — see `docs/adr/007-llm-provider-abstraction.md`.
6. **Zero code coupling with AIP or AEE.** This engine may optionally read AIP's
   `aip_decision_lineage_v1` files from disk to trace contamination back to a decision
   (see `docs/series/SERIES.md`) — never import either repo's code, never list either as
   a dependency.
7. **Every instrument fault measured on TEP is synthetic, by construction** — see
   `docs/adr/001-synthetic-fault-injection.md` and `docs/LIMITATIONS.md`. Never describe a
   TEP-based detection result as if it were a naturally-occurring fault example without
   that qualifier.
8. **`drift` and `noise_increase` carry a real-data caveat; `bias`/`stuck_at`/`dropout`
   don't** — see `docs/adr/003-instrument-fault-taxonomy.md` and `docs/LIMITATIONS.md`.
   The first two can false-positive on real TEP channels' own natural process dynamics;
   never report a "drift detected" or "noise increase detected" claim on real data
   without that qualifier.
9. **`disambiguation.concurrent_anomaly_count` uses only the three robust detectors**
   (`bias`, `stuck_at`, `dropout`) — never add `drift`/`noise_increase` back into it
   without re-verifying against real data first; the first attempt using all five
   failed outright (see `docs/adr/004-disambiguation-method.md`). A `noise_increase`-
   type instrument fault is invisible to this method by direct consequence — never
   report a disambiguation result on that fault type without the same caveat.
10. **`stuck_at`/`dropout` are this engine's recurring blind spot across methods, not
    one-off findings** — ADR-003's real-data caveat is for `drift`/`noise_increase`
    specifically, but ADR-004's disambiguation gap and ADR-005's decision-masking
    finding both point at `stuck_at`/`dropout` instead: faults that *remove*
    information are the ones a statistics-based method tends not to see. Keep this in
    mind before adding any new detector/feature on this engine — check whether it's
    sensitive to information content, not just mean/variance, before assuming it covers
    these two.
11. **Gate on probability/count *movement*, never on a bare threshold crossing, unless
    the threshold crossing itself was independently verified to be the right bar** —
    ADR-005's own false start (gating the decision-contamination test on a binary call
    flip, then finding most real cases move the probability without crossing it) is the
    concrete example; don't repeat that mistake in `04_agent_investigator`/
    `05_reporting` without checking first.

---

## Resolving the duckdb/pyreadr block (Windows Smart App Control)

`pyproject.toml` declares `duckdb>=1.0` (later phases) and `pyreadr>=0.5` (used now, by
`sie_core.data` to read TEP's `.RData` files). On a machine with Smart App Control on,
both hit the exact same block AIP documented and resolved — confirmed for `pyreadr`
2026-11-30 (`ImportError: DLL load failed while importing librdata: An Application
Control policy has blocked this file`, the identical failure mode as AIP's `duckdb`/
`ortools`). See AIP's `CLAUDE.md` "Resolving the duckdb/ortools block" section for the
full diagnosis and the WSL2 setup (same shared venv, same fix — install `pyreadr` there
the same way, no SIE-specific variant needed). All real-data work in this repo
(`01_instrument_health`'s and `02_disambiguation`'s notebooks, `sie_core.data`) runs via
WSL2 on this machine for this reason.

---

## Repo visibility and document sync

While this repo stays **private** on GitHub, every file needed to resume work on either
the desktop or the ASUS laptop gets committed and pushed: `CLAUDE.md`, `plan.md`,
`SESSION_LOG.md`, `NUMBERS.md`, `docs/adr/`, all of `docs/`, `pyproject.toml`,
`jupytext.toml`, `Makefile`, `src/sie_core/`, `tests/`, and the jupytext `.py` notebook
twins. Still excluded, unchanged: `data/` (re-fetchable via `docs/DATA.md` — download
path now real and working, see `sie_core/data.py`), `.ipynb` files (the `.py` twin is the
source of truth), the shared venv (lives in AIP), `mlruns/`.

This is visibility-conditional, not permanent — identical policy to AIP's and AEE's,
stated in AIP's `CLAUDE.md` in full; not re-derived here, just applied.

---

## When something breaks — debug order

1. Check this file's Environment section hasn't drifted from what's actually installed —
   it's written to stay honest about "not yet started," not to be assumed current forever.
2. Check the duckdb block above before assuming a future test failure is a real
   regression.
3. If the pre-commit hook rejects a commit, read its output literally — it names the
   exact file, line, and term.
