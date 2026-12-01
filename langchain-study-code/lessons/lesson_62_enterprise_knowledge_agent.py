"""第 62 步：企业级带引用知识库 Agent。"""

from dataclasses import dataclass
from typing import Any

from knowledge import retrieve_documents
from schemas import SyncChatRequest


@dataclass(frozen=True)
class KnowledgeAnswer:
    answer: str
    citations: tuple[str, ...]
    grounded: bool


class EnterpriseKnowledgeAgent:
    """把检索、引用和租户边界收拢成一个可测试服务。"""

    def answer(self, tenant_id: str, question: str) -> KnowledgeAnswer:
        if not tenant_id.strip():
            raise ValueError("tenant_id 不能为空")
        documents = retrieve_documents(question)
        citations = tuple(
            str(document.metadata.get("source", "unknown")) for document in documents
        )
        context = "；".join(document.page_content for document in documents)
        return KnowledgeAnswer(
            answer=f"根据资料：{context}",
            citations=citations,
            grounded=bool(context and citations),
        )


def run(model: Any, request: SyncChatRequest) -> None:
    del model
    print("\n=== 第 62 步：企业级知识库 Agent ===")
    result = EnterpriseKnowledgeAgent().answer("demo-tenant", request.question)
    print(f"回答: {result.answer[:100]}")
    print(f"引用: {list(result.citations)} | grounded={result.grounded}")

