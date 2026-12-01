"""第 14 步：带聊天历史的 RAG。"""

from typing import Any

from langchain_core.messages import AIMessage, HumanMessage

from schemas import SyncChatRequest
from vector_rag import build_vector_store

from .common import (
    build_history_aware_answer_chain,
    prepare_history_aware_rag_input,
)


def run(model: Any, request: SyncChatRequest) -> None:
    """先改写追问，再检索并结合历史回答。"""

    print("\n=== 第 14 步：带聊天历史的 RAG ===")
    print("核心概念：聊天历史 → 问题改写 → 检索 → 回答")

    vector_store = build_vector_store()
    retriever = vector_store.as_retriever(
        search_type="mmr",
        search_kwargs={"k": 2, "fetch_k": 6, "lambda_mult": 0.5},
    )
    answer_chain = build_history_aware_answer_chain(model)
    chat_history: list[Any] = []

    first_question = request.question
    first_input = prepare_history_aware_rag_input(
        model,
        retriever,
        first_question,
        chat_history,
    )
    first_answer = answer_chain.invoke(first_input)
    print(f"第 1 轮问题: {first_question}")
    print(f"第 1 轮独立检索问题: {first_input['standalone_question']}")
    print(f"第 1 轮回答: {first_answer}")

    chat_history.extend(
        [
            HumanMessage(content=first_question),
            AIMessage(content=first_answer),
        ]
    )

    follow_up = "它和 RunnableLambda 有什么区别？"
    second_input = prepare_history_aware_rag_input(
        model,
        retriever,
        follow_up,
        chat_history,
    )
    second_answer = answer_chain.invoke(second_input)
    print(f"\n第 2 轮追问: {follow_up}")
    print(f"改写后的独立检索问题: {second_input['standalone_question']}")
    print(f"第 2 轮回答: {second_answer}")
