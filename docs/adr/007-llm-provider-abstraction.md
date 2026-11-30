# ADR-007: No hardcoded LLM runtime

- **Status:** Accepted
- **Date:** 2026-11-30
- **Deciders:** Sumedh Bhalerao

## Context

`pyproject.toml` pinned `langchain-ollama>=0.1` directly in `dependencies`, even though
`04_agent_investigator` (the only phase that calls an LLM) has not started implementation
yet. A Stage 0 audit (2026-11-30) flagged this as a confirmed violation, identical to the
one found in Asset Economics Engine's `pyproject.toml` the same day: a provider-specific
client pinned as a direct dependency locks the project to one runtime before any code
exists that needs to make that choice. `.env.example` already referenced this ADR number
(`SIE_LLM_PROVIDER` etc., "see ADR-007") before this file existed — this ADR makes that
forward reference real rather than leaving it dangling.

This mirrors both sibling projects' equivalent decisions (AIP's `aip_signal/diagnose.py`
calls Ollama's REST API directly via `requests`; AEE's own ADR-005) — not shared code
(all three repos share zero code, per `docs/series/SERIES.md`), but the same
architectural principle independently applied a third time.

## Options considered

1. **Keep `langchain-ollama` as a direct dependency.** Simplest to write against, but
   locks the dependency manifest to one runtime before `04_agent_investigator` exists,
   and conflicts with `.env.example`'s already-stated provider-neutral shape.
2. **Raw HTTP against an OpenAI-compatible endpoint (or Ollama's native REST API), with a
   deterministic non-LLM fallback when unreachable.** Model/provider choice becomes a
   `.env` value, never an import. `langgraph` stays a dependency (its transitive
   `langchain-core` pull is not a provider-specific client) but no provider SDK is
   pinned directly.

## Decision

Option 2. Removed `langchain-ollama>=0.1` from `pyproject.toml`. When
`04_agent_investigator` is actually implemented, LLM calls go through raw HTTP against
`SIE_LLM_BASE_URL`, with a dry-run / rendered-prompt fallback when unreachable — never
through a provider-specific client import, regardless of which model `SIE_LLM_MODEL`
names at the time.

## Consequences

- `04_agent_investigator`'s eventual implementation must not re-add `langchain-ollama` or
  any other provider-specific LLM client to `dependencies`.
- Switching the reference model is a `.env` change, never a `pyproject.toml` change.
- This is the third of three identical findings/fixes across this program (AIP had none —
  it was already clean; AEE and SIE both had the same violation, now both fixed). No
  further repo in this series has this issue outstanding.
