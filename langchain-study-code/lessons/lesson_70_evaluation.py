"""第 70 步：用固定数据集做 Agent 回归评测。"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from schemas import SyncChatRequest


@dataclass(frozen=True)
class EvaluationCase:
    case_id: str
    question: str
    required_keywords: tuple[str, ...]


@dataclass(frozen=True)
class EvaluationReport:
    total: int
    passed: int
    score: float
    failures: tuple[str, ...]


DEFAULT_DATASET = (
    EvaluationCase("runnable", "什么是 Runnable？", ("Runnable", "链")),
    EvaluationCase("graph", "什么是 LangGraph？", ("LangGraph", "节点")),
    EvaluationCase("rag", "什么是 RAG？", ("RAG", "检索")),
)


def evaluate_agent(
    answer_fn: Callable[[str], str],
    dataset: tuple[EvaluationCase, ...] = DEFAULT_DATASET,
) -> EvaluationReport:
    failures: list[str] = []
    for case in dataset:
        answer = answer_fn(case.question).lower()
        if not all(keyword.lower() in answer for keyword in case.required_keywords):
            failures.append(case.case_id)
    passed = len(dataset) - len(failures)
    score = passed / len(dataset) if dataset else 1.0
    return EvaluationReport(len(dataset), passed, score, tuple(failures))


def run(model: Any, request: SyncChatRequest) -> None:
    del model

    def demo_agent(question: str) -> str:
        return f"LangChain Runnable 链和 LangGraph 节点可以完成 RAG 检索：{question}"

    report = evaluate_agent(demo_agent)
    print("\n=== 第 70 步：Agent 数据集回归评测 ===")
    print(f"当前问题: {request.question}")
    print(f"评测结果: {report.passed}/{report.total} | 得分: {report.score:.0%}")
    print(f"失败样例: {list(report.failures) or '无'}")
