# ADR-006: Agent evidence structure

- **Status:** Accepted
- **Date:** 2026-11-30
- **Deciders:** Sumedh Bhalerao

## Context

`00_charter/README.md` and `README.md`'s phase table already commit `04_agent_investigator`
to "a LangGraph agent that investigates flagged instruments and proposes root cause," and
`ADR-007` already locked the LLM-abstraction shape (raw HTTP against `SIE_LLM_BASE_URL`,
OpenAI-compatible, dry-run/fallback when unreachable). What was left open, and this ADR
decides: what evidence the agent gathers, how it's structured, and whether anything
requires human approval before taking effect.

## Decision: what the agent investigates

Given a `channel` + `fault_type` (or a real `fault_number`), it gathers the three verdicts
Phases 1-3 already measured and wrote to `data/processed/`:

1. **Health check** (`health_check_eval.json`, Phase 1) — detect/FP rate, whether this
   fault type is a known real-data limitation.
2. **Disambiguation** (`disambiguation_eval.json`, Phase 2) — instrument/process/none
   classification for this exact case.
3. **Decision contamination** (`contamination_eval.json`, Phase 3) — false-alarm
   probability movement, and this fault type's measured masking rate.

**Caveats are derived live from those same files, not a hand-maintained table**
(`sie_agent/tools.py:gather_evidence`): the "known limitation" caveat reads straight from
`health_check_eval.json`'s own `known_limitation_detectors` list; the "disambiguation
mismatch" caveat is the *general* form of ADR-004's `noise_increase` gap — it fires
whenever the disambiguation verdict's class doesn't match the case's own expected label,
not hardcoded to that one fault type; the masking caveat aggregates
`contamination_eval.json`'s `masking` dict by fault type at evidence-gathering time. This
keeps `docs/LIMITATIONS.md` the single source of truth instead of risking a second,
driftable copy of the same facts.

## Decision: no approval gate

AIP's own agent (`aip_agents/graph.py`) compiles with `interrupt_before=["approval"]`
because it creates an actionable, schedulable work order — a human must approve before
anything is enacted. **Confirmed with the user, not assumed**: SIE's Phase 4 agent only
investigates and proposes a root-cause narrative; nothing is scheduled or enacted, so
there's nothing that needs approval before it takes effect. `sie_agent/graph.py` compiles
with no interrupt.

## Decision: LLM call shape and fallback

`sie_agent/narrate.py` posts to `{SIE_LLM_BASE_URL}/chat/completions` (OpenAI-compatible
`messages` array) — not Ollama's native `/api/generate`, which AIP's own
`aip_signal/diagnose.py` happens to call directly. SIE's `.env.example` already committed
to an OpenAI-compatible base URL shape (`http://localhost:11434/v1`) before this ADR
existed, so this implementation matches that, not AIP's.

`narrate()` returns `{"text": ..., "source": "llm" | "dry_run" | "fallback"}` — a stronger,
more explicit version of `diagnose.py`'s bare `dry_run` flag, so nothing downstream can
mistake a fallback for a real model response. `dry_run=True` and any
`requests.exceptions.RequestException` both return the rendered prompt, tagged
accordingly — ADR-007's own literal "dry-run / rendered-prompt fallback" text, now real
code, not a forward reference.

## A real finding, checked not assumed

**No local LLM endpoint is reachable on this machine.** `curl` to `localhost:11434`
refused outright (errno 7) before this phase's code was written, and `nb06`'s own attempt
at a real call confirmed the same thing at run time, not from that earlier one-off check:
all three of its cases fell back to the rendered prompt. This phase's "real" verification
is therefore the evidence-gathering and graph structure, not an actual model-generated
narrative — stated plainly in `NUMBERS.md` and `nb06` itself, not disguised as something
it isn't.

**Direct consequence for groundedness**: `sie_agent/evaluation.py:grounded()` can only be
checked, on this machine, against the rendered-prompt fallback — which is grounded
tautologically, since the prompt is templated directly from the evidence it's checking
against. A genuinely meaningful groundedness test (catching an LLM inventing a claim not
in its evidence) needs an actual reachable endpoint to produce a real response to check.
Not attempted here; revisit if/when a local endpoint becomes available.

## A second real finding: `langgraph` needs WSL2 here too

Importing `sie_agent` (via `langgraph.checkpoint.memory`) failed on native Windows with
the identical Smart App Control block every other compiled extension in this program has
hit (`duckdb`/`ortools` in AIP, `pyreadr` here) — this time via `langgraph`'s transitive
`ormsgpack` dependency: `ImportError: DLL load failed while importing ormsgpack: An
Application Control policy has blocked this file`. **`scikit-learn` (Phase 3) did not hit
this; `langgraph` does** — confirms the block is per-extension, not something that can be
predicted from "is this a compiled package" alone, each needs its own check. Resolved the
same way as every prior instance: run via WSL2, same shared venv pattern.

## Consequences

- `sie_agent`'s own tests (`tests/test_agent.py`) and `04_agent_investigator`'s notebook
  must run via WSL2, same as every other real-data path in this repo — now for a second,
  independent reason (`pyreadr` and `langgraph` both block natively, for different
  underlying compiled dependencies).
- Any future claim this phase makes about a "root-cause narrative" must state whether
  `source` was `"llm"` or a fallback — never implied as a real model output when it wasn't.
- If a local LLM endpoint becomes reachable in a future session, `grounded()` should be
  re-run against a genuine response before trusting it as a meaningful check — the current
  dry-run-only verification doesn't exercise its actual failure mode (an LLM inventing an
  unsupported claim).
