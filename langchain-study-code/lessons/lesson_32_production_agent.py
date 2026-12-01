"""第 32 步：把前面学到的能力组合成一个综合 Agent。"""

import asyncio
from pathlib import Path
from typing import Any, NotRequired

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import tools_condition

from schemas import SyncChatRequest

from .lesson_26_tool_controls import AGENT_TOOLS, invoke_with_controls


class ProductionState(MessagesState):
    """综合 Agent 状态：消息之外还保存输入护栏结果。"""

    blocked: NotRequired[bool]


BLOCKED_PHRASES = ("删除数据库", "泄露密钥", "绕过权限", "盗取密码")
CHECKPOINT_PATH = Path(__file__).resolve().parents[1] / "data" / "lesson_32_agent.sqlite"


def build_production_agent_graph(model: Any, checkpointer: Any):
    """组合安全检查、异步工具控制、状态持久化和流式观测。"""

    model_with_tools = model.bind_tools(AGENT_TOOLS)

    def guard(state: ProductionState):
        question = str(getattr(state["messages"][-1], "content", ""))
        matched = next((item for item in BLOCKED_PHRASES if item in question), None)
        if matched is None:
            return {"blocked": False}
        return {
            "blocked": True,
            "messages": [
                AIMessage(content=f"请求包含高风险操作（{matched}），已拒绝执行。")
            ],
        }

    def route_guard(state: ProductionState) -> str:
        return "blocked" if state.get("blocked", False) else "agent"

    async def call_model(state: ProductionState):
        response = await model_with_tools.ainvoke(
            [
                SystemMessage(
                    content=(
                        "你是一个生产级学习助手。需要实时数据时调用工具，"
                        "不要编造工具结果；工具失败时明确说明限制。"
                    )
                ),
                *state["messages"],
            ]
        )
        return {"messages": [response]}

    async def execute_tools(state: ProductionState):
        semaphore = asyncio.Semaphore(2)
        messages = await asyncio.gather(
            *(
                invoke_with_controls(tool_call, semaphore)
                for tool_call in state["messages"][-1].tool_calls
            )
        )
        return {"messages": list(messages)}

    graph = StateGraph(ProductionState)
    graph.add_node("guard", guard)
    graph.add_node("agent", call_model)
    graph.add_node("tools", execute_tools)
    graph.add_edge(START, "guard")
    graph.add_conditional_edges(
        "guard",
        route_guard,
        {"agent": "agent", "blocked": END},
    )
    graph.add_conditional_edges("agent", tools_condition)
    graph.add_edge("tools", "agent")
    return graph.compile(checkpointer=checkpointer)


async def run_agent_async(model: Any, request: SyncChatRequest, checkpointer: Any) -> None:
    """以 updates 模式输出节点轨迹，便于接入日志和监控。"""

    graph = build_production_agent_graph(model, checkpointer)
    config = {
        "configurable": {"thread_id": "lesson-32-production"},
        "recursion_limit": 8,
        "tags": ["lesson-32", "production-agent"],
    }
    final_answer = ""
    async for update in graph.astream(
        {"messages": [HumanMessage(content=request.question)]},
        config,
        stream_mode="updates",
    ):
        for node_name, node_update in update.items():
            print(f"节点更新: {node_name}")
            for message in node_update.get("messages", []):
                if isinstance(message, AIMessage) and message.tool_calls:
                    print(f"工具调用数量: {len(message.tool_calls)}")
                elif isinstance(message, ToolMessage):
                    print(f"工具返回: {message.content}")
                elif getattr(message, "content", None):
                    final_answer = str(message.content)
    print(f"最终回答: {final_answer}")


def run(model: Any, request: SyncChatRequest) -> None:
    """运行综合 Agent；数据库文件让同一会话可以跨进程恢复。"""

    print("\n=== 第 32 步：综合生产级 Agent ===")
    CHECKPOINT_PATH.parent.mkdir(parents=True, exist_ok=True)

    async def run_with_persistent_checkpoint() -> None:
        async with AsyncSqliteSaver.from_conn_string(
            str(CHECKPOINT_PATH)
        ) as checkpointer:
            await run_agent_async(model, request, checkpointer)

    asyncio.run(run_with_persistent_checkpoint())
    print(f"检查点文件: {CHECKPOINT_PATH}")
