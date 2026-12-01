"""第 23 步：处理 Agent 工具错误并重试。"""

from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import BaseTool, tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import tools_condition

from schemas import SyncChatRequest

from .lesson_19_tool_calling import TOOLS

_SERVICE_ATTEMPTS: dict[str, int] = {}


@tool
def query_course_service(topic: str) -> str:
    """查询课程服务。retry-demo 会模拟第一次请求失败、第二次成功。"""

    attempt = _SERVICE_ATTEMPTS.get(topic, 0) + 1
    _SERVICE_ATTEMPTS[topic] = attempt
    print(f"query_course_service 实际执行次数: {attempt}")

    if topic == "retry-demo" and attempt == 1:
        raise RuntimeError("模拟上游课程服务临时不可用")
    return f"课程服务返回：{topic} 当前可以正常查询。"


AGENT_TOOLS: list[BaseTool] = [*TOOLS, query_course_service]
TOOL_MAP = {item.name: item for item in AGENT_TOOLS}


def execute_tool_with_retry(tool_call: dict[str, Any], max_attempts: int = 3):
    """执行单个工具，失败后重试，最终把结果包装成 ToolMessage。"""

    tool_name = tool_call["name"]
    selected_tool = TOOL_MAP.get(tool_name)
    if selected_tool is None:
        return ToolMessage(
            content=f"工具 {tool_name} 不存在。",
            tool_call_id=str(tool_call["id"]),
            name=tool_name,
        )

    last_error: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            result = selected_tool.invoke(tool_call["args"])
            return ToolMessage(
                content=str(result),
                tool_call_id=str(tool_call["id"]),
                name=tool_name,
            )
        except (RuntimeError, ValueError, TimeoutError) as exc:
            last_error = exc
            print(f"工具 {tool_name} 第 {attempt} 次失败: {exc}")

    return ToolMessage(
        content=(
            f"工具 {tool_name} 连续失败 {max_attempts} 次，最后一次错误：{last_error}"
        ),
        tool_call_id=str(tool_call["id"]),
        name=tool_name,
    )


def build_retry_graph(model: Any):
    """创建带节点级重试策略的 Agent 图。"""

    model_with_tools = model.bind_tools(AGENT_TOOLS)

    def call_model(state: MessagesState):
        response = model_with_tools.invoke(
            [
                SystemMessage(
                    content=(
                        "你是 Agent 的决策节点。只要用户提到 retry-demo，"
                        "必须调用 query_course_service，不要直接编造结果。"
                    )
                ),
                *state["messages"],
            ]
        )
        return {"messages": [response]}

    graph = StateGraph(MessagesState)
    graph.add_node("agent", call_model)

    def execute_tools(state: MessagesState):
        last_message = state["messages"][-1]
        return {
            "messages": [
                execute_tool_with_retry(tool_call)
                for tool_call in last_message.tool_calls
            ]
        }

    graph.add_node("tools", execute_tools)
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition)
    graph.add_edge("tools", "agent")
    return graph.compile(checkpointer=InMemorySaver())


def run(model: Any, request: SyncChatRequest) -> None:
    """演示临时工具错误、LangGraph 重试和最终回答。"""

    print("\n=== 第 23 步：Agent 工具错误与重试 ===")
    _SERVICE_ATTEMPTS.clear()
    graph = build_retry_graph(model)
    config = {
        "configurable": {"thread_id": "lesson-23-retry"},
        "recursion_limit": 8,
    }

    result = graph.invoke(
        {"messages": [HumanMessage(content=request.question)]},
        config,
    )
    print(f"Agent 最终回答: {result['messages'][-1].content}")
