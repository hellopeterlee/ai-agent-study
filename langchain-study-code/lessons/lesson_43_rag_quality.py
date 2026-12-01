"""第 43 步：评估 RAG 的召回率、精确率和引用覆盖率。"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from knowledge import retrieve_documents
from schemas import SyncChatRequest


@dataclass(frozen=True)
class RetrievalCase:
    question: str
    gold_sources: frozenset[str]


CASES = (
    RetrievalCase("什么是 Runnable？", frozenset({"runnable.md"})),
    RetrievalCase("LangGraph 如何保存状态？", frozenset({"langgraph.md"})),
)


def retrieval_metrics(
    retriever: Callable[[str], list[Any]],
    cases: tuple[RetrievalCase, ...] = CASES,
) -> dict[str, float]:
    """计算文档级 Precision、Recall 和 F1。"""

    true_positive = false_positive = false_negative = 0
    for case in cases:
        actual = {
            str(document.metadata.get("source", ""))
            for document in retriever(case.question)
        }
        true_positive += len(actual & case.gold_sources)
        false_positive += len(actual - case.gold_sources)
        false_negative += len(case.gold_sources - actual)
    precision = true_positive / max(true_positive + false_positive, 1)
    recall = true_positive / max(true_positive + false_negative, 1)
    f1 = 2 * precision * recall / max(precision + recall, 1e-9)
    return {"precision": precision, "recall": recall, "f1": f1}


def citation_coverage(citations: list[str], retrieved_sources: set[str]) -> float:
    """计算回答引用中有多少来源确实被检索到。"""

    if not citations:
        return 0.0
    return len(set(citations) & retrieved_sources) / len(set(citations))


def run(model: Any, request: SyncChatRequest) -> None:
    """运行本地检索质量评估。"""

    del model, request
    print("\n=== 第 43 步：生产级 RAG 质量评估 ===")
    metrics = retrieval_metrics(retrieve_documents)
    print(
        "Precision={precision:.0%}, Recall={recall:.0%}, F1={f1:.0%}".format(
            **metrics
        )
    )
    print("评估重点：召回到了什么、误召回了什么、答案引用是否覆盖")
