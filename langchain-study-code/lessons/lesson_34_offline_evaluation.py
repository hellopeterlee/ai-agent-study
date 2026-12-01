"""第 34 步：使用固定数据集做离线回归评估。"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from lessons.common import build_chain
from schemas import SyncChatRequest


@dataclass(frozen=True)
class EvaluationCase:
    """一条最小评估样例。"""

    question: str
    required_keywords: tuple[str, ...]


CASES = (
    EvaluationCase("什么是 Runnable？", ("Runnable", "链")),
    EvaluationCase("LangGraph 的节点和边分别是什么？", ("节点", "边")),
    EvaluationCase("什么是 Tool Calling？", ("工具",)),
)


def keyword_score(answer: str, required_keywords: tuple[str, ...]) -> float:
    """根据关键字覆盖率计算一个可重复的分数。"""

    if not required_keywords:
        return 1.0
    hits = sum(keyword.lower() in answer.lower() for keyword in required_keywords)
    return hits / len(required_keywords)


def evaluate_chain(
    answer_question: Callable[[str], str],
    cases: tuple[EvaluationCase, ...] = CASES,
) -> dict[str, Any]:
    """运行固定样例，返回总分和逐题结果。"""

    results = []
    for case in cases:
        answer = answer_question(case.question)
        score = keyword_score(answer, case.required_keywords)
        results.append({"question": case.question, "score": score})
    average = sum(item["score"] for item in results) / len(results)
    return {"average": average, "results": results}


def run(model: Any, request: SyncChatRequest) -> None:
    """使用当前模型运行固定评估集，并打印是否达到发布阈值。"""

    print("\n=== 第 34 步：离线评估与回归测试 ===")
    chain = build_chain(model)

    def answer_question(question: str) -> str:
        return str(
            chain.invoke(
                {"role": "LangChain 入门老师", "question": question}
            )
        )

    cases = (EvaluationCase(request.question, ()), *CASES)
    report = evaluate_chain(answer_question, cases)
    for item in report["results"]:
        print(f"评估问题: {item['question']} | 得分: {item['score']:.0%}")
    print(f"平均得分: {report['average']:.0%}")
    print("发布阈值: 80%" if report["average"] >= 0.8 else "未达到发布阈值")
