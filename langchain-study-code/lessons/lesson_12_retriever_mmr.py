"""第 12 步：Retriever 与 MMR。"""

from typing import Any

from knowledge import format_documents
from schemas import SyncChatRequest
from vector_rag import build_vector_store

from .common import build_retriever_rag_chain


def run(model: Any, request: SyncChatRequest) -> None:
    """使用 Retriever 和 MMR 检索相关资料。"""

    print("\n=== 第 12 步：Retriever 与 MMR ===")
    print("核心概念：VectorStore → Retriever → MMR → RAG")

    vector_store = build_vector_store()
    retriever = vector_store.as_retriever(
        search_type="mmr",
        search_kwargs={"k": 2, "fetch_k": 6, "lambda_mult": 0.5},
    )
    documents = retriever.invoke(request.question)

    print("Retriever 配置：")
    print("  search_type: mmr")
    print("  k: 2")
    print("  fetch_k: 6")
    print("  lambda_mult: 0.5")
    print("\nMMR 检索到的资料：")
    print(format_documents(documents))

    answer = build_retriever_rag_chain(model, retriever).invoke(request.question)
    print(f"\n模型回答: {answer}")
