"""第 28 步：为 LangChain 应用增加 LangSmith 追踪和本地评估。"""

import os
from typing import Any

from langchain_core.runnables import RunnableConfig
from langsmith import traceable

from lessons.common import build_chain
from schemas import SyncChatRequest

TEST_CASES = [
    {
        "question": "什么是 LangChain 的 Runnable？",
        "required_keywords": ("Runnable", "链"),
    },
    {
        "question": "LangGraph 的节点和边分别负责什么？",
        "required_keywords": ("节点", "边"),
    },
]


def tracing_status() -> str:
    """兼容新旧环境变量，告诉学习者当前是否配置了远程追踪。"""

    enabled = os.getenv("LANGSMITH_TRACING") or os.getenv("LANGCHAIN_TRACING_V2")
    api_key = os.getenv("LANGSMITH_API_KEY") or os.getenv("LANGCHAIN_API_KEY")
    if str(enabled).lower() == "true" and api_key:
        return "已启用 LangSmith 远程追踪"
    return "未启用远程追踪，将只运行本地评估"


@traceable(name="lesson-28-local-evaluation", run_type="chain")
def answer_question(chain: Any, question: str) -> str:
    """给一次评估调用命名；配置 LangSmith 后会自动出现在追踪项目中。"""

    return str(
        chain.invoke(
            {
                "role": "LangChain 入门老师",
                "question": question,
            },
            config=RunnableConfig(
                tags=["lesson-28", "evaluation"],
                metadata={"lesson": 28, "source": "local-test-cases"},
            ),
        )
    )


def evaluate_answer(answer: str, required_keywords: tuple[str, ...]) -> bool:
    """一个不需要额外模型的确定性评估器：检查回答是否覆盖关键词。"""

    return all(keyword.lower() in answer.lower() for keyword in required_keywords)


def run(model: Any, request: SyncChatRequest) -> None:
    """运行一条当前问题和两条回归样例，并输出通过率。"""

    print("\n=== 第 28 步：LangSmith 追踪与评估 ===")
    print(f"追踪状态: {tracing_status()}")
    chain = build_chain(model)
    cases = [
        {"question": request.question, "required_keywords": ()},
        *TEST_CASES,
    ]
    passed = 0
    for index, case in enumerate(cases, start=1):
        answer = answer_question(chain, case["question"])
        ok = evaluate_answer(answer, case["required_keywords"])
        passed += int(ok)
        print(f"评估样例 {index}: {'通过' if ok else '未通过'}")
        print(f"回答摘要: {answer[:120]}")
    print(f"本地评估结果: {passed}/{len(cases)} 通过")
