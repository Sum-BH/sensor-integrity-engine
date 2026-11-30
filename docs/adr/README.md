# Architecture Decision Records

| ADR | Title | Status |
|---|---|---|
| [001](001-synthetic-fault-injection.md) | Instrument faults are synthetically injected, never assumed native | Accepted |
| [002](002-notebook-first-jupytext.md) | Notebook-first development with jupytext pairing | Accepted |
| [003](003-instrument-fault-taxonomy.md) | Instrument-fault taxonomy, injection method, and detection method | Accepted |
| [004](004-disambiguation-method.md) | Sensor-fault vs. process-fault disambiguation method | Accepted |
| [005](005-decision-contamination-method.md) | Decision-contamination measurement method | Accepted |
| [006](006-agent-evidence-structure.md) | Agent evidence structure | Accepted |
| [007](007-llm-provider-abstraction.md) | No hardcoded LLM runtime | Accepted |

`000-template.md` is the blank ADR template, not a decision record. No ADR numbers remain
reserved — `006` was the last gap, filled when `04_agent_investigator` started, consistent
with this program's rule against deciding more than one phase ahead of what's executed.
`007` is numbered to match the reference `.env.example` already made to it before this
file existed.
