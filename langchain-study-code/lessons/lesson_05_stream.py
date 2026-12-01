"""第 5 步：流式输出。"""

from typing import Any

from schemas import SyncChatRequest

from .common import build_chain


def run(model: Any, request: SyncChatRequest) -> None:
    """观察回答如何逐块返回。"""

    print("\n=== 第 5 步：流式输出 ===")
    print("核心概念：chain.stream(...) 会持续产生输出块")
    print("模型回答: ", end="", flush=True)
    for chunk in build_chain(model).stream(
        {"role": "LangChain 入门老师", "question": request.question}
    ):
        print(chunk, end="", flush=True)
    print()
