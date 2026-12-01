"""第 16 步：LangGraph 条件分支与 RAG 兜底。"""

from collections.abc import Mapping
from typing import Any, Literal, TypedDict

from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

from knowledge import format_documents
from prompts import build_context_grade_prompt, build_rag_prompt
from schemas import SyncChatRequest


class RetrievalGrade(BaseModel):
    """模型对检索资料的相关性判断。"""

    relevant: bool = Field(description="资料是否足以回答当前问题")
    reason: str = Field(description="做出判断的简短理由")


class ConditionalRAGState(TypedDict, total=False):
    """条件 RAG 图共享的状态。"""

    question: str
    documents: list[Document]
    context: str
    relevant: bool
    grade_reason: str
    answer: str


def _require_state_value(state: Mapping[str, Any], key: str) -> Any:
    """读取当前节点必须存在的状态字段。"""

    value = state.get(key)
    if value is None:
        raise RuntimeError(f"条件 RAG 状态缺少必需字段: {key}")
    return value


def build_conditional_rag_graph(model: Any, retriever: Any):
    """创建带资料评估和兜底分支的 RAG 图。"""

    grade_chain = build_context_grade_prompt() | model.with_structured_output(
        RetrievalGrade
    )
    answer_chain = build_rag_prompt() | model | StrOutputParser()

    def retrieve(state: ConditionalRAGState) -> dict[str, Any]:
        documents = retriever.invoke(_require_state_value(state, "question"))
        return {
            "documents": documents,
            "context": format_documents(documents),
        }

    def grade_context(state: ConditionalRAGState) -> dict[str, Any]:
        documents = state.get("documents", [])
        if not documents:
            return {
                "relevant": False,
                "grade_reason": "没有检索到任何资料",
            }

        grade = grade_chain.invoke(
            {
                "question": _require_state_value(state, "question"),
                "context": _require_state_value(state, "context"),
            }
        )
        return {
            "relevant": grade.relevant,
            "grade_reason": grade.reason,
        }

    def route_after_grade(
        state: ConditionalRAGState,
    ) -> Literal["answer", "fallback"]:
        return "answer" if state.get("relevant", False) else "fallback"

    def answer(state: ConditionalRAGState) -> dict[str, str]:
        return {
            "answer": answer_chain.invoke(
                {
                    "context": _require_state_value(state, "context"),
                    "question": _require_state_value(state, "question"),
                }
            )
        }

    def fallback(state: ConditionalRAGState) -> dict[str, str]:
        return {
            "answer": "资料不足，我无法基于当前知识库可靠回答这个问题。"
        }

    graph = StateGraph(ConditionalRAGState)
    graph.add_node("retrieve", retrieve)
    graph.add_node("grade_context", grade_context)
    graph.add_node("answer", answer)
    graph.add_node("fallback", fallback)
    graph.add_edge(START, "retrieve")
    graph.add_edge("retrieve", "grade_context")
    graph.add_conditional_edges(
        "grade_context",
        route_after_grade,
        {
            "answer": "answer",
            "fallback": "fallback",
        },
    )
    graph.add_edge("answer", END)
    graph.add_edge("fallback", END)
    return graph.compile()


def run(model: Any, request: SyncChatRequest) -> None:
    """分别演示可回答分支和资料不足分支。"""

    print("\n=== 第 16 步：条件分支与 RAG 兜底 ===")
    print("核心概念：Retrieve → Grade → Answer / Fallback")
    print("工作流：START → retrieve → grade_context → answer / fallback → END")

    from vector_rag import build_vector_store

    vector_store = build_vector_store()
    retriever = vector_store.as_retriever(
        search_type="mmr",
        search_kwargs={"k": 2, "fetch_k": 6, "lambda_mult": 0.5},
    )
    rag_graph = build_conditional_rag_graph(model, retriever)

    answerable_state = rag_graph.invoke({"question": request.question})
    print("\n可回答问题：")
    print(f"  资料判断: {answerable_state['relevant']}")
    print(f"  判断理由: {answerable_state['grade_reason']}")
    print(f"  模型回答: {answerable_state['answer']}")

    unknown_question = "请介绍量子纠缠的实验发展史。"
    fallback_state = rag_graph.invoke({"question": unknown_question})
    print("\n资料不足问题：")
    print(f"  问题: {unknown_question}")
    print(f"  资料判断: {fallback_state['relevant']}")
    print(f"  判断理由: {fallback_state['grade_reason']}")
    print(f"  模型回答: {fallback_state['answer']}")
