"""第 31 步：通过 MCP 把外部工具接入 LangGraph Agent。

同一个文件有两个模式：

    uv run python lessons/lesson_31_mcp_tools.py --server

主程序会通过 stdio 启动这个文件，因此不需要单独部署 MCP 服务。
"""

import asyncio
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from mcp.server.fastmcp import FastMCP

from schemas import SyncChatRequest

mcp_server = FastMCP("lesson-31-course-server")


@mcp_server.tool()
def lookup_course(topic: str) -> str:
    """查询课程目录中的主题介绍。"""

    courses = {
        "LangChain": "LangChain 负责模型、Prompt、工具和检索等应用组件。",
        "LangGraph": "LangGraph 用节点、边和状态编排有循环的 Agent 工作流。",
        "MCP": "MCP 是连接模型应用与外部工具、资源和提示的开放协议。",
    }
    return courses.get(topic, f"课程目录中暂时没有主题：{topic}")


def build_mcp_agent_graph(model: Any, tools: list[Any]):
    """使用从 MCP 服务器加载的工具创建 LangGraph Agent。"""

    model_with_tools = model.bind_tools(tools)

    def call_model(state: MessagesState):
        response = model_with_tools.invoke(
            [
                SystemMessage(
                    content=(
                        "你是课程助手。关于课程主题的问题必须调用 MCP 提供的工具，"
                        "不要凭空编造目录信息。"
                    )
                ),
                *state["messages"],
            ]
        )
        return {"messages": [response]}

    graph = StateGraph(MessagesState)
    graph.add_node("agent", call_model)
    graph.add_node("tools", ToolNode(tools))
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition)
    graph.add_edge("tools", "agent")
    return graph.compile(checkpointer=InMemorySaver())


async def run_agent_async(model: Any, question: str) -> None:
    """启动本地 MCP stdio 服务，加载工具，再运行 Agent。"""

    server_file = str(Path(__file__).resolve())
    client = MultiServerMCPClient(
        {
            "course": {
                "command": sys.executable,
                "args": [server_file, "--server"],
                "transport": "stdio",
                "cwd": str(PROJECT_ROOT),
            }
        }
    )
    tools = await client.get_tools()
    print(f"从 MCP 服务器加载的工具: {[item.name for item in tools]}")

    graph = build_mcp_agent_graph(model, tools)
    config = {
        "configurable": {"thread_id": "lesson-31-mcp"},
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
                    print(f"MCP 工具调用: {message.tool_calls}")
                elif isinstance(message, ToolMessage):
                    print(f"MCP 工具返回: {message.content}")
                elif getattr(message, "content", None):
                    final_answer = str(message.content)
    print(f"Agent 最终回答: {final_answer}")


def run(model: Any, request: SyncChatRequest) -> None:
    """演示 MCP 工具发现、加载和执行。"""

    print("\n=== 第 31 步：MCP 外部工具接入 ===")
    asyncio.run(run_agent_async(model, request.question))


if __name__ == "__main__" and "--server" in sys.argv:
    mcp_server.run(transport="stdio")
