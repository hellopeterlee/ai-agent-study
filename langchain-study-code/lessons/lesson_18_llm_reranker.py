"""第 18 步：使用 LLM Reranker 重排候选文档。"""

from typing import Any

from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from pydantic import BaseModel, Field

from knowledge import format_documents
from prompts import build_rag_prompt, build_rerank_prompt
from schemas import SyncChatRequest
from vector_rag import build_vector_store

from .lesson_17_hybrid_retrieval import HybridRetriever


class RerankResult(BaseModel):
    """LLM Reranker 返回的排序结果。"""

    ranked_indexes: list[int] = Field(
        description="候选文档编号，按相关性从高到低排列"
    )
    reason: str = Field(description="排序依据的简短说明")


def reorder_documents(
    documents: list[Document],
    ranked_indexes: list[int],
    top_k: int = 2,
) -> list[Document]:
    """清理模型返回的编号，并按排序结果选择文档。"""

    selected: list[Document] = []
    seen_indexes: set[int] = set()
    for index in ranked_indexes:
        if index in seen_indexes or not 0 <= index < len(documents):
            continue
        selected.append(documents[index])
        seen_indexes.add(index)
        if len(selected) == top_k:
            return selected

    for index, document in enumerate(documents):
        if index not in seen_indexes:
            selected.append(document)
        if len(selected) == top_k:
            break
    return selected


def run(model: Any, request: SyncChatRequest) -> None:
    """演示候选检索、LLM 重排和最终回答。"""

    print("\n=== 第 18 步：LLM Reranker 重排 ===")
    print("核心概念：候选检索 → LLM 重排 → Top K → 回答")

    vector_store = build_vector_store()
    hybrid_retriever = HybridRetriever(
        vector_store,
        candidate_k=4,
        top_k=4,
    )
    candidates = hybrid_retriever.invoke(request.question)
    print(f"候选文档数: {len(candidates)}")
    for index, document in enumerate(candidates):
        print(f"  [{index}] {document.page_content}")

    candidate_text = "\n\n".join(
        f"[{index}] {document.page_content}"
        for index, document in enumerate(candidates)
    )
    rerank_chain = build_rerank_prompt() | model.with_structured_output(
        RerankResult
    )
    rerank_result = rerank_chain.invoke(
        {
            "question": request.question,
            "candidates": candidate_text,
        }
    )
    reranked_documents = reorder_documents(
        candidates,
        rerank_result.ranked_indexes,
        top_k=2,
    )

    print(f"\n模型返回的排序: {rerank_result.ranked_indexes}")
    print(f"排序理由: {rerank_result.reason}")
    print("重排后的资料：")
    print(format_documents(reranked_documents))

    answer_chain = build_rag_prompt() | model | StrOutputParser()
    answer = answer_chain.invoke(
        {
            "context": format_documents(reranked_documents),
            "question": request.question,
        }
    )
    print(f"\n模型回答: {answer}")
