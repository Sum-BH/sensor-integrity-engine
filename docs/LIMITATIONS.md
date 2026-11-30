# docs/LIMITATIONS.md

Seeded now, grows every phase. Refusal over hallucination — a limitation recorded honestly
is a project asset, not an embarrassment.

## Every TEP-based instrument fault is synthetic, by construction

TEP's documented 20-fault taxonomy contains no sensor/instrument-fault class (see
`docs/adr/001-synthetic-fault-injection.md`), so every instrument fault this engine
trains or evaluates against on TEP is synthetically injected. Any detection/
disambiguation result measured against TEP demonstrates performance against *this
engine's own injected fault model*, not against a naturally-occurring, independently
labelled instrument fault. This must be stated next to every such result, not implied
away by describing it simply as "a sensor fault" without the qualifier.

## 3W's instrument-fault relevance is unverified, not assumed either way

Unlike TEP, 3W has not yet been checked for whether its documented event taxonomy
includes anything resembling a sensor/instrument fault (see `docs/DATA.md`). Until
`02_disambiguation` actually checks, don't assume 3W either does or doesn't offer a
stronger (real-world, non-synthetic) validation path than TEP — state it as unverified,
not as a known gap or a known asset.

## This engine's fleet is two public benchmarks, not a real operator's instrumentation

Same framing as AEE's equivalent limitation: results here demonstrate a method on TEP and
3W, not a validated audit of any specific real plant's instrumentation. Never framed as
"this is what your sensors are doing" — only as "this is what this method finds on these
public benchmarks, and how confident that finding can honestly be."

## No LLM runtime hardcoded — and no agent-investigator output exists yet

`04_agent_investigator` has not been implemented. `docs/adr/007-llm-provider-abstraction.md`
records the provider-abstraction decision now, ahead of that phase, specifically so the
dependency is never pinned to one runtime when that code is written — but no
investigation output from this phase should be treated as existing until it actually
does.
