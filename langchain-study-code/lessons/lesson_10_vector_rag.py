"""第 10 步：向量检索 RAG。"""

from typing import Any

from knowledge import format_documents
from schemas import SyncChatRequest
from vector_rag import build_vector_store, create_embeddings

from .common import build_vector_rag_chain


def run(model: Any, request: SyncChatRequest) -> None:
    """使用向量相似度替代关键词匹配。"""

    print("\n=== 第 10 步：向量检索 RAG ===")
    print("核心概念：文本 → 向量 → 相似度检索 → Prompt → 模型")
    vector_store = build_vector_store()
    documents = vector_store.similarity_search(request.question, k=2)
    vector_dimension = len(create_embeddings().embed_query(request.question))
    print(f"向量维度: {vector_dimension}")
    print("检索到的资料：")
    print(format_documents(documents))
    answer = build_vector_rag_chain(model, vector_store).invoke(request.question)
    print(f"\n模型回答: {answer}")
