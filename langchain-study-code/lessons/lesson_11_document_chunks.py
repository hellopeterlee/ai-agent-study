"""第 11 步：文档切分与 Chunk 检索。"""

from typing import Any

from knowledge import format_documents, split_documents
from schemas import SyncChatRequest
from vector_rag import build_vector_store

from .common import build_vector_rag_chain


def run(model: Any, request: SyncChatRequest) -> None:
    """先切分文档，再建立向量索引。"""

    print("\n=== 第 11 步：文档切分与 Chunk 检索 ===")
    print("核心概念：Document → RecursiveCharacterTextSplitter → Chunk")
    chunks = split_documents()
    vector_store = build_vector_store(chunks)
    print("原始文档数: 4")
    print(f"切分后的 Chunk 数: {len(chunks)}")
    print("Chunk 示例：")
    for index, chunk in enumerate(chunks, start=1):
        print(f"  {index}. {chunk.metadata['source']}: {chunk.page_content}")

    documents = vector_store.similarity_search(request.question, k=2)
    print("\n检索到的 Chunk：")
    print(format_documents(documents))
    answer = build_vector_rag_chain(model, vector_store).invoke(request.question)
    print(f"\n模型回答: {answer}")
