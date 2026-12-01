"""第 20 步：使用 LangGraph 编排一个可以调用工具的 Agent。"""

from typing import Any

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from schemas import SyncChatRequest

from .lesson_19_tool_calling import TOOLS


def build_agent_graph(model: Any):
    """创建 agent → tools → agent 的循环图。"""

    model_with_tools = model.bind_tools(TOOLS)

    def call_model(state: MessagesState):
        response = model_with_tools.invoke(state["messages"])
        return {"messages": [response]}

    graph = StateGraph(MessagesState)
    graph.add_node("agent", call_model)
    graph.add_node("tools", ToolNode(TOOLS))

    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition)
    graph.add_edge("tools", "agent")

    return graph.compile(checkpointer=InMemorySaver())


def run(model: Any, request: SyncChatRequest) -> None:
    """运行 Agent，并观察它在节点之间循环。"""

    print("\n=== 第 20 步：LangGraph Agent 循环 ===")
    print("流程：START → agent → tools → agent → END")

    graph = build_agent_graph(model)
    config = {
        "configurable": {"thread_id": "lesson-20"},
        "recursion_limit": 8,
    }
    final_state: MessagesState | None = None

    for state in graph.stream(
        {"messages": [HumanMessage(content=request.question)]},
        config,
        stream_mode="values",
    ):
        final_state = state
        latest_message = state["messages"][-1]
        print(f"当前消息类型: {type(latest_message).__name__}")
        if isinstance(latest_message, AIMessage) and latest_message.tool_calls:
            print(f"Agent 决定调用工具: {latest_message.tool_calls}")
        elif latest_message.type == "tool":
            print(f"工具节点返回: {latest_message.content}")

    if final_state is not None:
        final_message = final_state["messages"][-1]
        print(f"\nAgent 最终回答: {final_message.content}")
