"""第 6 步：RunnableParallel 与 RunnableLambda。"""

from typing import Any

from schemas import SyncChatRequest

from .common import build_parallel_chain


def run(model: Any, request: SyncChatRequest) -> None:
    """并行运行多个 Runnable，再汇总结果。"""

    print("\n=== 第 6 步：RunnableParallel + RunnableLambda ===")
    print("核心概念：一个输入可以同时进入多个处理分支")
    result = build_parallel_chain(model).invoke(request.question)
    print(f"原始问题: {result['original_question']}")
    print(f"清理后的问题: {result['normalized_question']}")
    print(f"问题长度: {result['question_length']} 个字符")
    print(f"模型回答: {result['answer']}")
