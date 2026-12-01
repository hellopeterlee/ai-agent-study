"""第 26 步：给 Agent 工具增加超时、取消和并发上限。"""

import asyncio
from time import perf_counter
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import BaseTool, tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import tools_condition

from schemas import SyncChatRequest


@tool
async def controlled_weather(city: str, delay_seconds: float = 0.2) -> str:
    """查询天气，delay_seconds 用来模拟上游服务耗时。"""

    await asyncio.sleep(delay_seconds)
    return f"{city}：晴，12 到 24 摄氏度。"


@tool
async def controlled_learning_progress(topic: str, delay_seconds: float = 0.2) -> str:
    """查询学习进度，delay_seconds 用来模拟上游服务耗时。"""

    await asyncio.sleep(delay_seconds)
    return f"{topic}：已经学习到 Agent 工具调用和 LangGraph。"


AGENT_TOOLS: list[BaseTool] = [controlled_weather, controlled_learning_progress]
TOOL_MAP = {item.name: item for item in AGENT_TOOLS}
MAX_CONCURRENCY = 2
TOOL_TIMEOUT_SECONDS = 0.5


async def invoke_with_controls(
    tool_call: dict[str, Any], semaphore: asyncio.Semaphore
) -> ToolMessage:
    """统一执行工具：限制并发数，并在超时后返回可供模型理解的错误。"""

    tool_name = str(tool_call["name"])
    selected_tool = TOOL_MAP.get(tool_name)
    if selected_tool is None:
        result = f"工具 {tool_name} 不存在。"
    else:
        try:
            async with semaphore:
                result = await asyncio.wait_for(
                    selected_tool.ainvoke(tool_call.get("args", {})),
                    timeout=TOOL_TIMEOUT_SECONDS,
                )
        except TimeoutError:
            result = (
                f"工具 {tool_name} 超时（超过 {TOOL_TIMEOUT_SECONDS:.1f} 秒），"
                "请稍后重试或使用其他数据源。"
            )
        except asyncio.CancelledError:
            result = f"工具 {tool_name} 已被取消。"
        except Exception as exc:  # noqa: BLE001 - 课堂中把工具错误交还给 Agent
            result = f"工具 {tool_name} 执行失败：{exc}"

    return ToolMessage(
        content=str(result),
        tool_call_id=str(tool_call["id"]),
        name=tool_name,
    )


def build_controlled_agent_graph(model: Any):
    """创建带并发限制和超时保护的异步 Agent 图。"""

    model_with_tools = model.bind_tools(AGENT_TOOLS)

    async def call_model(state: MessagesState):
        response = await model_with_tools.ainvoke(
            [
                SystemMessage(
                    content=(
                        "你是受控 Agent。如果用户同时询问天气和学习进度，"
                        "分别调用工具；不要猜测工具结果。"
                    )
                ),
                *state["messages"],
            ]
        )
        return {"messages": [response]}

    async def execute_tools(state: MessagesState):
        last_message = state["messages"][-1]
        semaphore = asyncio.Semaphore(MAX_CONCURRENCY)
        started_at = perf_counter()
        results = await asyncio.gather(
            *(
                invoke_with_controls(tool_call, semaphore)
                for tool_call in last_message.tool_calls
            )
        )
        print(
            f"受控执行 {len(results)} 个工具，耗时约 "
            f"{perf_counter() - started_at:.2f} 秒，并发上限为 {MAX_CONCURRENCY}"
        )
        return {"messages": list(results)}

    graph = StateGraph(MessagesState)
    graph.add_node("agent", call_model)
    graph.add_node("tools", execute_tools)
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition)
    graph.add_edge("tools", "agent")
    return graph.compile(checkpointer=InMemorySaver())


async def run_agent_async(model: Any, question: str) -> None:
    """异步运行 Agent，并保留一个确定性的超时演示。"""

    semaphore = asyncio.Semaphore(MAX_CONCURRENCY)
    demo_started_at = perf_counter()
    demo_results = await asyncio.gather(
        invoke_with_controls(
            {"name": "controlled_weather", "id": "demo-ok", "args": {"city": "北京"}},
            semaphore,
        ),
        invoke_with_controls(
            {
                "name": "controlled_learning_progress",
                "id": "demo-timeout",
                "args": {"topic": "LangChain", "delay_seconds": 1.0},
            },
            semaphore,
        ),
    )
    print(f"控制演示耗时约 {perf_counter() - demo_started_at:.2f} 秒")
    for result in demo_results:
        print(f"控制演示结果: {result.content}")

    graph = build_controlled_agent_graph(model)
    config = {
        "configurable": {"thread_id": "lesson-26-controls"},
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
    """演示工具超时、取消和并发上限。"""

    print("\n=== 第 26 步：工具超时、取消与并发控制 ===")
    asyncio.run(run_agent_async(model, request.question))
