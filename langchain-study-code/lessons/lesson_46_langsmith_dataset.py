"""第 46 步：准备 LangSmith 数据集和线上评估入口。"""

from dataclasses import dataclass
from typing import Any

from lessons.lesson_34_offline_evaluation import keyword_score
from schemas import SyncChatRequest


@dataclass(frozen=True)
class DatasetExample:
    """可以上传到 LangSmith Dataset 的最小样例。"""

    question: str
    reference_keywords: tuple[str, ...]


DATASET = (
    DatasetExample("什么是 Runnable？", ("Runnable", "链")),
    DatasetExample("LangGraph 的节点是什么？", ("节点",)),
    DatasetExample("什么是 RAG？", ("检索",)),
)


def evaluate_local(
    answer_question: Any,
    examples: tuple[DatasetExample, ...] = DATASET,
) -> dict[str, Any]:
    """先在本地评估；远程 LangSmith 只是保存数据和追踪结果。"""

    results = []
    for example in examples:
        answer = str(answer_question(example.question))
        results.append(
            {
                "input": example.question,
                "score": keyword_score(answer, example.reference_keywords),
            }
        )
    average = sum(item["score"] for item in results) / len(results)
    return {"examples": results, "average": average}


def publish_dataset_if_configured(
    dataset_name: str,
    examples: tuple[DatasetExample, ...] = DATASET,
) -> str:
    """可选地创建 LangSmith 数据集；没有 Key 时不影响本地学习。"""

    try:
        from langsmith import Client

        client = Client()
        dataset = client.create_dataset(dataset_name=dataset_name)
        client.create_examples(
            inputs=[{"question": item.question} for item in examples],
            outputs=[{"keywords": list(item.reference_keywords)} for item in examples],
            dataset_id=dataset.id,
        )
        return f"已创建 LangSmith 数据集: {dataset.name}"
    except Exception as exc:  # noqa: BLE001 - 可选远程能力不能阻断本地学习
        return f"未发布远程数据集（本地仍可用）: {type(exc).__name__}"


def run(model: Any, request: SyncChatRequest) -> None:
    """用真实模型跑本地数据集，并展示可选远程发布入口。"""

    print("\n=== 第 46 步：LangSmith 数据集与线上评估 ===")

    def answer_question(question: str) -> str:
        response = model.invoke(question)
        return str(response.content)

    report = evaluate_local(answer_question, (DatasetExample(request.question, ()), *DATASET))
    print(f"本地数据集平均得分: {report['average']:.0%}")
    print("远程发布函数已准备：publish_dataset_if_configured('langchain-study-46')")
    print(f"样例数量: {len(report['examples'])}")
