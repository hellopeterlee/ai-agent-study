"""第 21 步：使用 Checkpointer 保存 Agent 的多轮会话。"""

from typing import Any

from langchain_core.messages import HumanMessage

from schemas import SyncChatRequest

from .lesson_20_langgraph_agent import build_agent_graph


def run(model: Any, request: SyncChatRequest) -> None:
    """演示同一个 thread_id 如何保留 Agent 的历史状态。"""

    print("\n=== 第 21 步：Agent 记忆与多轮会话 ===")
    graph = build_agent_graph(model)
    config = {
        "configurable": {"thread_id": "lesson-21-user-a"},
        "recursion_limit": 8,
    }

    questions = [request.question, "那上海呢？"]
    for turn, question in enumerate(questions, start=1):
        print(f"\n--- 第 {turn} 轮用户问题 ---")
        print(question)
        result = graph.invoke(
            {"messages": [HumanMessage(content=question)]},
            config,
        )
        print(f"Agent 回答: {result['messages'][-1].content}")

        snapshot = graph.get_state(config)
        message_count = len(snapshot.values["messages"])
        print(f"当前 thread_id 的消息数量: {message_count}")

    new_thread_config = {
        "configurable": {"thread_id": "lesson-21-user-b"},
        "recursion_limit": 8,
    }
    new_snapshot = graph.get_state(new_thread_config)
    print(
        f"新 thread_id 的历史消息数量: {len(new_snapshot.values.get('messages', []))}"
    )
