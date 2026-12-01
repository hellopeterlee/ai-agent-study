"""第 13 步：Metadata 过滤与来源引用。"""

from typing import Any

from knowledge import format_documents_with_metadata
from prompts import build_citation_rag_prompt
from schemas import SyncChatRequest
from vector_rag import build_vector_store

from .common import build_retriever_rag_chain


def run(model: Any, request: SyncChatRequest) -> None:
    """使用元数据过滤并要求模型返回来源。"""

    print("\n=== 第 13 步：Metadata 过滤与来源引用 ===")
    print("核心概念：Document.metadata → filter → 来源引用")

    vector_store = build_vector_store(
        collection_name="langchain_study_metadata",
    )
    retriever = vector_store.as_retriever(
        search_kwargs={"k": 2, "filter": {"topic": "runnable"}},
    )
    documents = retriever.invoke(request.question)

    print("Retriever 过滤条件：")
    print("  topic: runnable")
    print("\n过滤后的资料：")
    print(format_documents_with_metadata(documents))

    answer = build_retriever_rag_chain(
        model,
        retriever,
        formatter=format_documents_with_metadata,
        prompt=build_citation_rag_prompt(),
    ).invoke(request.question)
    print(f"\n模型回答: {answer}")
