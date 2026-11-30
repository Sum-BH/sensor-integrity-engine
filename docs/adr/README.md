# Architecture Decision Records

| ADR | Title | Status |
|---|---|---|
| [001](001-synthetic-fault-injection.md) | Instrument faults are synthetically injected, never assumed native | Accepted |
| [007](007-llm-provider-abstraction.md) | No hardcoded LLM runtime | Accepted |

`000-template.md` is the blank ADR template, not a decision record. ADR numbers 002-006
are an intentional gap, not missing files: those decisions (fault taxonomy/injection
parameters, disambiguation method, decision-contamination measurement details, agent
evidence structure) belong to `01_instrument_health`-`04_agent_investigator` and get
written when those phases actually start, consistent with this program's rule against
deciding more than one phase ahead of what's executed. `007` is numbered to match the
reference `.env.example` already made to it before this file existed.
