"""第 22 步：使用 interrupt 实现 Agent 人工确认。"""

from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import BaseTool, tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.types import Command, interrupt

from schemas import SyncChatRequest

from .lesson_19_tool_calling import TOOLS


@tool
def send_message(recipient: str, content: str) -> str:
    """向指定收件人发送消息。这里使用返回值模拟真实发送服务。"""

    return f"模拟发送成功：已向 {recipient} 发送消息：{content}"


AGENT_TOOLS: list[BaseTool] = [*TOOLS, send_message]


def build_approval_graph(model: Any):
    """创建带人工确认节点的 Agent 图。"""

    model_with_tools = model.bind_tools(AGENT_TOOLS)
    tool_node = ToolNode(AGENT_TOOLS)

    def call_model(state: MessagesState):
        response = model_with_tools.invoke(
            [
                SystemMessage(
                    content=(
                        "你是 Agent 的决策节点，不负责在聊天中向真人请求确认。"
                        "查询类问题可以直接调用工具；如果用户要求发送消息，"
                        "必须直接调用 send_message，人工确认由程序的 interrupt 节点负责。"
                    )
                ),
                *state["messages"],
            ]
        )
        return {"messages": [response]}

    def execute_tools_with_approval(state: MessagesState):
        """高风险工具执行前暂停，等待人工决定。"""

        last_message = state["messages"][-1]
        risky_calls = [
            tool_call
            for tool_call in last_message.tool_calls
            if tool_call["name"] == send_message.name
        ]
        if not risky_calls:
            return tool_node.invoke(state)

        decision = interrupt(
            {
                "type": "human_approval_required",
                "message": "Agent 请求发送消息，是否允许执行？",
                "tool_calls": risky_calls,
            }
        )
        approved = decision is True or (
            isinstance(decision, dict) and decision.get("approved") is True
        )
        if approved:
            return tool_node.invoke(state)

        return {
            "messages": [
                ToolMessage(
                    content="人工审核拒绝了这次发送消息请求。",
                    tool_call_id=str(tool_call["id"]),
                    name=tool_call["name"],
                )
                for tool_call in risky_calls
            ]
        }

    graph = StateGraph(MessagesState)
    graph.add_node("agent", call_model)
    graph.add_node("tools", execute_tools_with_approval)
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition)
    graph.add_edge("tools", "agent")
    return graph.compile(checkpointer=InMemorySaver())


def run(model: Any, request: SyncChatRequest) -> None:
    """演示暂停图、查看中断信息、人工批准后恢复执行。"""

    print("\n=== 第 22 步：Agent 人工确认与暂停恢复 ===")
    graph = build_approval_graph(model)
    config = {
        "configurable": {"thread_id": "lesson-22-approval"},
        "recursion_limit": 8,
    }
    result = graph.invoke(
        {"messages": [HumanMessage(content=request.question)]},
        config,
    )
    interrupts = result.get("__interrupt__", ())
    if not interrupts:
        print(f"本次没有触发人工确认，Agent 回答: {result['messages'][-1].content}")
        return

    print(f"Agent 已暂停，等待确认: {interrupts[0].value}")
    print("演示环境自动批准；真实应用应先展示给用户，再根据用户选择恢复。")
    resumed_result = graph.invoke(Command(resume={"approved": True}), config)
    print(f"恢复后的 Agent 回答: {resumed_result['messages'][-1].content}")
