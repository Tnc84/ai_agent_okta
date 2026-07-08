from functools import lru_cache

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


@lru_cache
def get_agent_graph():  # type: ignore[no-untyped-def]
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

    return builder.compile()
