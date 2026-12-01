"""第 10 步和第 11 步使用的千帆在线语义向量检索。"""

from collections.abc import Sequence
from functools import lru_cache
from pathlib import Path
from typing import Any

import httpx
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings

from knowledge import KNOWLEDGE_BASE
from settings import get_settings


class QianfanEmbeddings(Embeddings):
    """通过千帆 Embedding API 生成语义向量，不在本地下载模型。"""

    def __init__(self, api_key: str, base_url: str, model: str) -> None:
        if not api_key.isascii():
            raise ValueError(
                "QIANFAN_API_KEY 必须填写千帆控制台生成的实际 API Key，"
                "不能包含中文、说明文字或中文标点"
            )
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model

    def _embed_batch(self, texts: list[str]) -> list[list[float]]:
        response = httpx.post(
            f"{self.base_url}/embeddings",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json={"model": self.model, "input": texts},
            timeout=60.0,
        )
        response.raise_for_status()
        payload: dict[str, Any] = response.json()
        data = payload.get("data", [])
        if len(data) != len(texts):
            raise RuntimeError("千帆 Embedding 返回的向量数量与输入文本数量不一致")

        return [
            item["embedding"] for item in sorted(data, key=lambda item: item["index"])
        ]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """批量生成文档向量；千帆单次最多发送 16 条文本。"""

        embeddings: list[list[float]] = []
        for start in range(0, len(texts), 16):
            embeddings.extend(self._embed_batch(texts[start : start + 16]))
        return embeddings

    def embed_query(self, text: str) -> list[float]:
        """生成查询向量。"""

        return self._embed_batch([text])[0]


@lru_cache(maxsize=1)
def create_embeddings() -> QianfanEmbeddings:
    """从环境变量读取千帆配置，创建可复用的在线 Embedding 客户端。"""

    settings = get_settings()
    if settings.qianfan_api_key is None:
        raise RuntimeError("缺少 QIANFAN_API_KEY，请在 .env 中配置千帆 API Key")

    return QianfanEmbeddings(
        api_key=settings.qianfan_api_key.get_secret_value(),
        base_url=settings.qianfan_base_url,
        model=settings.qianfan_embedding_model,
    )


def _collection_name(documents: Sequence[Document] | None) -> str:
    """为原始文档和切分后的 Chunk 使用不同集合，便于对比学习。"""

    return (
        "langchain_study_chunks"
        if documents is not None
        else "langchain_study_documents"
    )


def build_vector_store(
    documents: Sequence[Document] | None = None,
    *,
    collection_name: str | None = None,
) -> Chroma:
    """创建或打开持久化 Chroma 向量库。"""

    source_documents = list(documents or KNOWLEDGE_BASE)
    store = Chroma(
        collection_name=collection_name or _collection_name(documents),
        embedding_function=create_embeddings(),
        persist_directory=str(Path(__file__).parent / "data" / "chroma"),
    )

    # 已有集合时直接复用，避免每次启动都重复调用千帆 Embedding API。
    if not store.get(limit=1).get("ids"):
        store.add_documents(source_documents)
    return store
