"""第 17 步：混合检索与 RRF 重排。"""

from collections import defaultdict
from typing import Any

from langchain_core.documents import Document

from knowledge import format_documents, retrieve_documents
from schemas import SyncChatRequest
from vector_rag import build_vector_store

from .common import build_retriever_rag_chain


class HybridRetriever:
    """合并关键词检索和向量检索结果的 Retriever。"""

    def __init__(
        self,
        vector_store: Any,
        *,
        candidate_k: int = 4,
        top_k: int = 2,
        rrf_k: int = 60,
    ) -> None:
        self.vector_store = vector_store
        self.candidate_k = candidate_k
        self.top_k = top_k
        self.rrf_k = rrf_k
        self._cached_question: str | None = None
        self._cached_documents: list[Document] = []
        self.last_trace: dict[str, Any] = {}

    @staticmethod
    def _document_key(document: Document) -> str:
        return (
            f"{document.metadata.get('source', '')}:"
            f"{document.page_content}"
        )

    def invoke(self, question: str) -> list[Document]:
        """执行两路检索，再使用 RRF 分数融合排名。"""

        if question == self._cached_question:
            return self._cached_documents

        keyword_documents = retrieve_documents(question, limit=self.candidate_k)
        vector_documents = self.vector_store.similarity_search(
            question,
            k=self.candidate_k,
        )

        scores: defaultdict[str, float] = defaultdict(float)
        documents_by_key: dict[str, Document] = {}
        for ranked_documents in (keyword_documents, vector_documents):
            for rank, document in enumerate(ranked_documents, start=1):
                key = self._document_key(document)
                documents_by_key[key] = document
                scores[key] += 1 / (self.rrf_k + rank)

        ranked_keys = sorted(
            scores,
            key=lambda key: scores[key],
            reverse=True,
        )
        fused_documents = [
            documents_by_key[key] for key in ranked_keys[: self.top_k]
        ]
        self.last_trace = {
            "keyword_documents": keyword_documents,
            "vector_documents": vector_documents,
            "fused_documents": fused_documents,
            "scores": scores,
        }
        self._cached_question = question
        self._cached_documents = fused_documents
        return fused_documents


def run(model: Any, request: SyncChatRequest) -> None:
    """演示关键词、向量和 RRF 融合后的检索结果。"""

    print("\n=== 第 17 步：混合检索与 RRF 重排 ===")
    print("核心概念：关键词检索 + 向量检索 → RRF → RAG")

    vector_store = build_vector_store()
    retriever = HybridRetriever(vector_store)
    documents = retriever.invoke(request.question)
    trace = retriever.last_trace

    print(f"关键词候选数: {len(trace['keyword_documents'])}")
    print(f"向量候选数: {len(trace['vector_documents'])}")
    print("\nRRF 重排后的资料：")
    print(format_documents(documents))
    print("\nRRF 分数：")
    for document in documents:
        key = retriever._document_key(document)
        preview = document.page_content[:24]
        print(
            f"  {document.metadata['source']} | {preview}...: "
            f"{trace['scores'][key]:.6f}"
        )

    answer = build_retriever_rag_chain(model, retriever).invoke(request.question)
    print(f"\n模型回答: {answer}")
