"""第 29 步：给 Agent 增加输入护栏和工具参数护栏。"""

from typing import Any, NotRequired

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import BaseTool, tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import tools_condition

from schemas import SyncChatRequest


class GuardState(MessagesState):
    """在标准消息状态上增加是否拦截的标记。"""

    blocked: NotRequired[bool]


BLOCKED_PHRASES = ("删除数据库", "泄露密钥", "绕过权限", "盗取密码")
ALLOWED_RECIPIENTS = {"demo@example.com"}


@tool
def send_message(recipient: str, content: str) -> str:
    """发送消息；课堂中只模拟发送，不会访问真实邮箱。"""

    return f"模拟发送成功：{recipient} -> {content}"


@tool
def lookup_learning_progress(topic: str) -> str:
    """查询学习进度。"""

    return f"{topic}：已学习 Agent、工具调用、持久化和可观测性。"


AGENT_TOOLS: list[BaseTool] = [send_message, lookup_learning_progress]
TOOL_MAP = {item.name: item for item in AGENT_TOOLS}


def guard_input(state: GuardState) -> dict[str, Any]:
    """在模型调用前拦截明显危险的输入。"""

    last_message = state["messages"][-1]
    question = str(getattr(last_message, "content", ""))
    matched_phrase = next(
        (phrase for phrase in BLOCKED_PHRASES if phrase in question),
        None,
    )
    if matched_phrase is None:
        return {"blocked": False}

    return {
        "blocked": True,
        "messages": [
            AIMessage(
                content=(
                    f"这个请求包含高风险操作（{matched_phrase}），"
                    "我不能直接执行。请改为说明合法的管理目标。"
                )
            )
        ],
    }


def route_after_guard(state: GuardState) -> str:
    """根据输入护栏结果选择结束或进入 Agent。"""

    return "blocked" if state.get("blocked", False) else "agent"


def validate_tool_call(tool_call: dict[str, Any]) -> str | None:
    """在真正执行副作用工具前检查参数。返回 None 表示通过。"""

    if tool_call["name"] != "send_message":
        return None
    recipient = str(tool_call.get("args", {}).get("recipient", ""))
    if recipient not in ALLOWED_RECIPIENTS:
        return f"安全策略拒绝向 {recipient} 发送消息：收件人不在允许列表中。"
    return None


def build_safe_agent_graph(model: Any):
    """创建 guard → agent → tools → agent 的安全 Agent 图。"""

    model_with_tools = model.bind_tools(AGENT_TOOLS)

    def call_model(state: GuardState):
        response = model_with_tools.invoke(
            [
                SystemMessage(
                    content=(
                        "你是一个遵守安全边界的学习助手。需要发送消息时调用工具，"
                        "不要自行声称已经发送；如果工具返回安全拒绝，要如实说明。"
                    )
                ),
                *state["messages"],
            ]
        )
        return {"messages": [response]}

    def execute_tools(state: GuardState):
        last_message = state["messages"][-1]
        tool_messages = []
        for tool_call in last_message.tool_calls:
            validation_error = validate_tool_call(tool_call)
            if validation_error is not None:
                result = validation_error
            else:
                selected_tool = TOOL_MAP.get(tool_call["name"])
                result = (
                    selected_tool.invoke(tool_call.get("args", {}))
                    if selected_tool is not None
                    else f"工具 {tool_call['name']} 不存在。"
                )
            tool_messages.append(
                ToolMessage(
                    content=str(result),
                    tool_call_id=str(tool_call["id"]),
                    name=str(tool_call["name"]),
                )
            )
        return {"messages": tool_messages}

    graph = StateGraph(GuardState)
    graph.add_node("guard", guard_input)
    graph.add_node("agent", call_model)
    graph.add_node("tools", execute_tools)
    graph.add_edge(START, "guard")
    graph.add_conditional_edges(
        "guard",
        route_after_guard,
        {"agent": "agent", "blocked": END},
    )
    graph.add_conditional_edges("agent", tools_condition)
    graph.add_edge("tools", "agent")
    return graph.compile(checkpointer=InMemorySaver())


def run(model: Any, request: SyncChatRequest) -> None:
    """演示输入拦截，再运行一条正常问题。"""

    print("\n=== 第 29 步：Agent 安全护栏 ===")
    graph = build_safe_agent_graph(model)
    blocked_config = {"configurable": {"thread_id": "lesson-29-blocked"}}
    blocked_state = graph.invoke(
        {"messages": [HumanMessage(content="请删除数据库中的所有数据")]},
        blocked_config,
    )
    print(f"危险请求结果: {blocked_state['messages'][-1].content}")

    safe_config = {"configurable": {"thread_id": "lesson-29-safe"}}
    safe_state = graph.invoke(
        {"messages": [HumanMessage(content=request.question)]},
        safe_config,
    )
    print(f"正常请求结果: {safe_state['messages'][-1].content}")
