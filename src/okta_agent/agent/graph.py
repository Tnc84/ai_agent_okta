from typing import Any

from langgraph.graph import END, START, StateGraph

from okta_agent.agent.nodes import (
    audit_finalize,
    intent_detection,
    policy_precheck,
    response_synthesis,
    tool_execution,
    tool_selection,
)
from okta_agent.agent.state import AgentState

_compiled_graph: Any = None


def _build(checkpointer: Any = None) -> Any:
    builder = StateGraph(AgentState)
    builder.add_node("intent_detection", intent_detection)
    builder.add_node("tool_selection", tool_selection)
    builder.add_node("policy_precheck", policy_precheck)
    builder.add_node("tool_execution", tool_execution)
    builder.add_node("response_synthesis", response_synthesis)
    builder.add_node("audit_finalize", audit_finalize)

    builder.add_edge(START, "intent_detection")
    builder.add_edge("intent_detection", "tool_selection")
    builder.add_edge("tool_selection", "policy_precheck")
    builder.add_edge("policy_precheck", "tool_execution")
    builder.add_edge("tool_execution", "response_synthesis")
    builder.add_edge("response_synthesis", "audit_finalize")
    builder.add_edge("audit_finalize", END)

    return builder.compile(checkpointer=checkpointer)


def init_agent_graph(checkpointer: Any = None) -> Any:
    """Compile the graph once at startup, optionally with a persistent checkpointer."""
    global _compiled_graph
    _compiled_graph = _build(checkpointer)
    return _compiled_graph


def get_agent_graph() -> Any:
    """Return the compiled graph, lazily building a checkpointer-less one if needed."""
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = _build()
    return _compiled_graph
