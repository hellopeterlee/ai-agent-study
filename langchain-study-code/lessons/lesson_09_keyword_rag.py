"""第 9 步：最小 RAG。"""

from typing import Any

from knowledge import format_documents, retrieve_documents
from schemas import SyncChatRequest

from .common import build_rag_chain


def run(model: Any, request: SyncChatRequest) -> None:
    """先检索本地资料，再让模型基于资料回答。"""

    print("\n=== 第 9 步：最小 RAG ===")
    print("核心概念：Retrieve → Augment → Generate")
    documents = retrieve_documents(request.question)
    print("检索到的资料：")
    print(format_documents(documents))
    answer = build_rag_chain(model).invoke(request.question)
    print(f"\n模型回答: {answer}")
