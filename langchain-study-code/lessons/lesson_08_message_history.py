"""第 8 步：多轮对话与消息历史。"""

from typing import Any

from langchain_core.messages import HumanMessage
from langchain_core.runnables import RunnableConfig

from schemas import SyncChatRequest

from .common import build_conversation_graph


def run(model: Any, request: SyncChatRequest) -> None:
    """使用 thread_id 管理内存中的多轮对话。"""

    print("\n=== 第 8 步：多轮对话与消息历史 ===")
    print("核心概念：StateGraph + Checkpointer + thread_id")

    chat = build_conversation_graph(model)
    config: RunnableConfig = {"configurable": {"thread_id": "lesson-8"}}

    first_state = chat.invoke(
        {"messages": [HumanMessage(content=request.question)]},
        config=config,
    )
    print(f"第 1 轮回答: {first_state['messages'][-1].content}")
    print(f"当前历史消息数: {len(first_state['messages'])}")

    second_state = chat.invoke(
        {"messages": [HumanMessage(content="你还记得我刚才的问题吗？请简短复述。")]},
        config=config,
    )
    print(f"第 2 轮回答: {second_state['messages'][-1].content}")
    print(f"当前历史消息数: {len(second_state['messages'])}")
