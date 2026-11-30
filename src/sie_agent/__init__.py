"""sie_agent: LangGraph investigation agent + LLM narration (ADR-006/007).
Second of this engine's two capped packages -- covers Phases 4-5, the only
code in this repo that may ever touch an LLM. `sie_core` stays LLM-free."""

from sie_agent.evaluation import grounded  # noqa: F401
from sie_agent.graph import build_graph  # noqa: F401
from sie_agent.narrate import narrate, render_prompt  # noqa: F401
from sie_agent.report import generate_audit_report, render_markdown, summarize  # noqa: F401
from sie_agent.settings import Settings, settings  # noqa: F401
from sie_agent.tools import Evidence, gather_evidence  # noqa: F401

__version__ = "0.2.0"
