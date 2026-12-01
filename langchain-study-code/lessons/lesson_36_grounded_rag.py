"""第 36 步：给 RAG 回答增加引用和可信度校验。"""

from typing import Any

from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

from knowledge import format_documents_with_metadata, retrieve_documents
from schemas import SyncChatRequest


class GroundedAnswer(BaseModel):
    """要求模型同时返回答案、引用来源和信心分数。"""

    answer: str = Field(description="只能根据资料回答的内容")
    citations: list[str] = Field(default_factory=list, description="使用的 source 名称")
    confidence: float = Field(ge=0, le=1, description="0 到 1 之间的回答信心")


GROUNDING_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "你是严谨的 RAG 助手，只能根据资料回答；必须返回使用过的 source 名称。",
        ),
        (
            "human",
            (
                "资料：\n{context}\n\n问题：{question}\n"
                "请返回结构化答案、引用来源和 0 到 1 的信心分数。"
            ),
        ),
    ]
)


def validate_grounding(answer: GroundedAnswer, documents: list[Document]) -> list[str]:
    """检查引用是否真的存在于本次检索结果中。"""

    available_sources = {
        str(document.metadata.get("source", "")) for document in documents
    }
    errors = []
    if not answer.answer.strip():
        errors.append("回答为空")
    unknown_sources = set(answer.citations) - available_sources
    if unknown_sources:
        errors.append(f"引用了未检索到的来源: {sorted(unknown_sources)}")
    return errors


def answer_with_grounding(model: Any, question: str) -> tuple[GroundedAnswer, list[Document]]:
    """检索资料、调用结构化输出模型，并返回资料供后续校验。"""

    documents = retrieve_documents(question)
    answer = (GROUNDING_PROMPT | model.with_structured_output(GroundedAnswer)).invoke(
        {
            "context": format_documents_with_metadata(documents),
            "question": question,
        }
    )
    return answer, documents


def run(model: Any, request: SyncChatRequest) -> None:
    """运行带引用的 RAG，并在引用不可信时明确报警。"""

    print("\n=== 第 36 步：RAG 引用与可信度校验 ===")
    answer, documents = answer_with_grounding(model, request.question)
    errors = validate_grounding(answer, documents)
    print(f"回答: {answer.answer}")
    print(f"引用: {answer.citations}")
    print(f"信心: {answer.confidence:.0%}")
    print(f"引用校验: {'通过' if not errors else '；'.join(errors)}")
