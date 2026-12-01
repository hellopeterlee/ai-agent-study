"""第 25 步：并发执行多个工具调用。"""

import asyncio
from time import perf_counter, sleep
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import BaseTool, tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import tools_condition

from schemas import SyncChatRequest


@tool
def slow_weather(city: str) -> str:
    """查询城市天气，模拟一个耗时 0.4 秒的服务。"""

    sleep(0.4)
    return f"{city}：晴，12 到 24 摄氏度。"


@tool
def slow_learning_progress(topic: str) -> str:
    """查询学习进度，模拟一个耗时 0.4 秒的服务。"""

    sleep(0.4)
    return f"{topic}：已经学习模型调用、RAG、LangGraph 和 Tool Calling。"


AGENT_TOOLS: list[BaseTool] = [slow_weather, slow_learning_progress]
TOOL_MAP = {item.name: item for item in AGENT_TOOLS}


async def invoke_tool_call(tool_call: dict[str, Any]) -> ToolMessage:
    """异步执行一个工具调用。BaseTool.ainvoke 会处理同步工具。"""

    tool_name = tool_call["name"]
    selected_tool = TOOL_MAP.get(tool_name)
    if selected_tool is None:
        result = f"工具 {tool_name} 不存在。"
    else:
        result = await selected_tool.ainvoke(tool_call["args"])

    return ToolMessage(
        content=str(result),
        tool_call_id=str(tool_call["id"]),
        name=tool_name,
    )


def build_async_agent_graph(model: Any):
    """创建使用异步节点并发执行工具的 Agent 图。"""

    model_with_tools = model.bind_tools(AGENT_TOOLS)

    async def call_model(state: MessagesState):
        response = await model_with_tools.ainvoke(
            [
                SystemMessage(
                    content=(
                        "你是异步 Agent。如果用户同时询问天气和学习进度，"
                        "必须分别调用对应工具，不要自行编造结果。"
                    )
                ),
                *state["messages"],
            ]
        )
        return {"messages": [response]}

    async def execute_tools(state: MessagesState):
        last_message = state["messages"][-1]
        started_at = perf_counter()
        tool_messages = await asyncio.gather(
            *(invoke_tool_call(tool_call) for tool_call in last_message.tool_calls)
        )
        elapsed = perf_counter() - started_at
        print(f"并发执行 {len(tool_messages)} 个工具，耗时约 {elapsed:.2f} 秒")
        return {"messages": list(tool_messages)}

    graph = StateGraph(MessagesState)
    graph.add_node("agent", call_model)
    graph.add_node("tools", execute_tools)
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition)
    graph.add_edge("tools", "agent")
    return graph.compile(checkpointer=InMemorySaver())


async def run_agent_async(model: Any, question: str) -> None:
    """异步运行 Agent，并观察节点更新。"""

    graph = build_async_agent_graph(model)
    config = {
        "configurable": {"thread_id": "lesson-25-async"},
        "recursion_limit": 8,
    }
    final_answer = ""
    async for update in graph.astream(
        {"messages": [HumanMessage(content=question)]},
        config,
        stream_mode="updates",
    ):
        for node_name, node_update in update.items():
            print(f"节点更新: {node_name}")
            for message in node_update.get("messages", []):
                if isinstance(message, AIMessage) and message.tool_calls:
                    print(f"Agent 工具调用数量: {len(message.tool_calls)}")
                elif isinstance(message, ToolMessage):
                    print(f"工具返回: {message.content}")
                elif getattr(message, "content", None):
                    final_answer = str(message.content)

    print(f"\nAgent 最终回答: {final_answer}")


def run(model: Any, request: SyncChatRequest) -> None:
    """演示多个工具调用的异步并发执行。"""

    print("\n=== 第 25 步：异步 Agent 与并发工具调用 ===")
    asyncio.run(run_agent_async(model, request.question))
