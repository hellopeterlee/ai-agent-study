"""第 15 步：使用 LangGraph 编排 RAG 工作流。"""

from collections.abc import Mapping
from typing import Any, TypedDict

from langchain_core.documents import Document
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

from knowledge import format_documents
from schemas import SyncChatRequest

from .common import (
    build_history_aware_answer_chain,
    rewrite_question_for_retrieval,
)


class RAGState(TypedDict, total=False):
    """LangGraph RAG 工作流共享的状态。"""

    question: str
    chat_history: list[BaseMessage]
    standalone_question: str
    documents: list[Document]
    context: str
    answer: str


def _require_state_value(state: Mapping[str, Any], key: str) -> Any:
    """读取节点声明为可选、但当前阶段必须存在的状态字段。"""

    value = state.get(key)
    if value is None:
        raise RuntimeError(f"LangGraph 状态缺少必需字段: {key}")
    return value


def build_rag_graph(model: Any, retriever: Any):
    """创建带问题改写、检索、回答和历史保存节点的 RAG 图。"""

    answer_chain = build_history_aware_answer_chain(model)

    def rewrite_question(state: RAGState) -> dict[str, str]:
        standalone_question = rewrite_question_for_retrieval(
            model,
            _require_state_value(state, "question"),
            state.get("chat_history", []),
        )
        return {"standalone_question": standalone_question}

    def retrieve(state: RAGState) -> dict[str, Any]:
        documents = retriever.invoke(
            _require_state_value(state, "standalone_question")
        )
        return {
            "documents": documents,
            "context": format_documents(documents),
        }

    def answer(state: RAGState) -> dict[str, str]:
        result = answer_chain.invoke(
            {
                "chat_history": state.get("chat_history", []),
                "question": _require_state_value(state, "question"),
                "context": _require_state_value(state, "context"),
            }
        )
        return {"answer": result}

    def save_turn(state: RAGState) -> dict[str, list[BaseMessage]]:
        history = state.get("chat_history", [])
        return {
            "chat_history": [
                *history,
                HumanMessage(content=_require_state_value(state, "question")),
                AIMessage(content=_require_state_value(state, "answer")),
            ]
        }

    graph = StateGraph(RAGState)
    graph.add_node("rewrite_question", rewrite_question)
    graph.add_node("retrieve", retrieve)
    graph.add_node("answer", answer)
    graph.add_node("save_turn", save_turn)
    graph.add_edge(START, "rewrite_question")
    graph.add_edge("rewrite_question", "retrieve")
    graph.add_edge("retrieve", "answer")
    graph.add_edge("answer", "save_turn")
    graph.add_edge("save_turn", END)
    return graph.compile(checkpointer=InMemorySaver())


def run(model: Any, request: SyncChatRequest) -> None:
    """运行两轮 RAG，观察 LangGraph 如何保存和传递状态。"""

    print("\n=== 第 15 步：LangGraph 编排 RAG ===")
    print("核心概念：State → 节点 → 边 → Checkpointer")
    print("工作流：rewrite_question → retrieve → answer → save_turn")

    from vector_rag import build_vector_store

    vector_store = build_vector_store()
    retriever = vector_store.as_retriever(
        search_type="mmr",
        search_kwargs={"k": 2, "fetch_k": 6, "lambda_mult": 0.5},
    )
    rag_graph = build_rag_graph(model, retriever)
    config: RunnableConfig = {"configurable": {"thread_id": "lesson-15"}}

    first_state = rag_graph.invoke(
        {"question": request.question},
        config=config,
    )
    print(
        f"\n第 1 轮独立检索问题: "
        f"{_require_state_value(first_state, 'standalone_question')}"
    )
    print(f"第 1 轮回答: {_require_state_value(first_state, 'answer')}")
    print(
        f"第 1 轮历史消息数: "
        f"{len(_require_state_value(first_state, 'chat_history'))}"
    )

    follow_up = "它和 RunnableLambda 有什么区别？"
    second_state = rag_graph.invoke(
        {"question": follow_up},
        config=config,
    )
    print(f"\n第 2 轮追问: {follow_up}")
    print(
        f"第 2 轮独立检索问题: "
        f"{_require_state_value(second_state, 'standalone_question')}"
    )
    print(f"第 2 轮回答: {_require_state_value(second_state, 'answer')}")
    print(
        f"第 2 轮历史消息数: "
        f"{len(_require_state_value(second_state, 'chat_history'))}"
    )
