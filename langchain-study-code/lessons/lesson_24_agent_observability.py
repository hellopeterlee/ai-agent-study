"""第 24 步：观察 Agent 的节点执行轨迹。"""

from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from schemas import SyncChatRequest

from .lesson_20_langgraph_agent import build_agent_graph


def print_node_update(node_name: str, node_update: Any) -> None:
    """以适合初学者阅读的方式打印一个节点的状态更新。"""

    print(f"\n节点更新: {node_name}")
    if not isinstance(node_update, dict):
        print(f"更新内容: {node_update}")
        return

    print(f"更新字段: {list(node_update)}")
    for message in node_update.get("messages", []):
        if isinstance(message, AIMessage) and message.tool_calls:
            print(f"  Agent 工具调用: {message.tool_calls}")
        elif isinstance(message, ToolMessage):
            print(f"  工具返回: {message.content}")
        elif getattr(message, "content", None):
            print(f"  模型内容: {message.content}")


def run(model: Any, request: SyncChatRequest) -> None:
    """演示 updates 流和最终 Checkpointer 状态。"""

    print("\n=== 第 24 步：Agent 可观测性与执行轨迹 ===")
    graph = build_agent_graph(model)
    config = {
        "configurable": {"thread_id": "lesson-24-observability"},
        "recursion_limit": 8,
    }

    for update in graph.stream(
        {"messages": [HumanMessage(content=request.question)]},
        config,
        stream_mode="updates",
    ):
        for node_name, node_update in update.items():
            print_node_update(node_name, node_update)

    snapshot = graph.get_state(config)
    messages = snapshot.values.get("messages", [])
    print(f"\n检查点消息总数: {len(messages)}")
    print(f"检查点下次节点: {snapshot.next}")
