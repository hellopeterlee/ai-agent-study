"""第 4 步：组装 LCEL 链。"""

from typing import Any

from schemas import SyncChatRequest

from .common import build_chain


def run(model: Any, request: SyncChatRequest) -> None:
    """用 LCEL 管道连接 Prompt、模型和输出解析器。"""

    print("\n=== 第 4 步：组装 LCEL 链 ===")
    print("核心概念：prompt | model | StrOutputParser()")
    answer = build_chain(model).invoke(
        {"role": "LangChain 入门老师", "question": request.question}
    )
    print(f"解析后的字符串: {answer}")
