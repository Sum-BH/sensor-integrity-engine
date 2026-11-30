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
├── pyproject.toml              # single project (not yet a uv workspace — see Environment)
├── 00_charter/                  # problem framing, scope, contamination definition (P0 — done)
├── 01_instrument_health/        # per-sensor health checks — not started
├── 02_disambiguation/           # sensor fault vs. real process/asset fault — not started
├── 03_decision_contamination/   # quantify downstream decision contamination — not started
├── 04_agent_investigator/       # LangGraph agent, root-cause investigation — not started
├── 05_reporting/                # audit report generation — not started
├── docs/
│   ├── adr/                     # 001 (synthetic fault injection), 007 (LLM abstraction); 002-006 reserved
│   ├── series/                   # SERIES.md, byte-identical across all three repos
│   ├── DATA.md, LIMITATIONS.md
└── scripts/check_vocab.py        # pre-commit hook target, byte-identical across all three repos
```

This is the narrowest repo in the series by design (each project narrower than the last).
No `src/` package and no notebook exist yet in this checkout, because no phase past
00_charter has started implementation. Do not scaffold phase 1+ code ahead of an explicit
instruction to start that phase (see Standing rules).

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

As of this checkout, `pyproject.toml` declares the dependency stack this engine will
eventually need, but **no dependency has actually been installed into the shared venv
yet, and there is no installable package** — `01_instrument_health` is where that starts.
Don't claim a tested environment state here that doesn't exist; when phase 1 actually
begins, install its dependencies with `uv pip install <package>` (or `-e .` once a
`[build-system]` and a real package exist) and record the result honestly in this file
and `plan.md`, the same way AIP's and AEE's `CLAUDE.md`/`plan.md` do.

`start.ps1` exports `UV_PROJECT_ENVIRONMENT` before activating the shared venv — without
it, `uv run`/`uv pip install` would silently create a separate `.venv` here instead of
using the shared one (same failure mode documented in AIP's and AEE's `CLAUDE.md`).

---

## Standing rules — never break these

1. **Nothing is done** without: green test run (or an honestly documented reason it
   couldn't run) + updated `plan.md` entry + a measured figure in `NUMBERS.md` once one
   exists to measure (not yet — no phase has run).
2. **No proprietary data.** TEP and 3W (see `docs/DATA.md`) or synthetic data only.
3. **Generic vocabulary only.** No employer names, no terms from the banned list in
   `scripts/check_vocab.py` anywhere in code, docs, comments, or commit messages. The
   pre-commit hook (`.githooks/pre-commit` → `scripts/check_vocab.py`) enforces this
   automatically.
4. **Scope guardrail: work only on the current phase.** `00_charter` is done; don't add
   `01_instrument_health`+ code without an explicit instruction to start that phase —
   this program's W2 rule (never work more than one phase ahead of what's actually been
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

---

## Resolving the duckdb block (Windows Smart App Control)

`pyproject.toml` already declares `duckdb>=1.0` for later phases. On a machine with Smart
App Control on, this will hit the exact same block AIP documented and resolved — see
AIP's `CLAUDE.md` "Resolving the duckdb/ortools block" section for the full diagnosis and
the WSL2 setup (same shared venv, same fix, no SIE-specific variant needed; SIE doesn't
use `ortools`, so only the `duckdb` half of that section applies here).

---

## Repo visibility and document sync

While this repo stays **private** on GitHub, every file needed to resume work on either
the desktop or the ASUS laptop gets committed and pushed: `CLAUDE.md`, `plan.md`,
`SESSION_LOG.md`, `docs/adr/`, all of `docs/`, `pyproject.toml`. Still excluded, unchanged:
`data/` (re-fetchable via `docs/DATA.md` once a download path exists), the shared venv
(lives in AIP), `mlruns/`.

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
