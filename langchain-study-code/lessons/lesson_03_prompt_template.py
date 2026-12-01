"""第 3 步：使用 Prompt 模板。"""

from typing import Any

from schemas import SyncChatRequest

from .common import build_prompt, print_result


def run(model: Any, request: SyncChatRequest) -> None:
    """把固定提示词和动态输入分开。"""

    print("\n=== 第 3 步：使用 Prompt 模板 ===")
    print("核心概念：模板先格式化，再交给模型")
    messages = build_prompt().format_messages(
        role="LangChain 入门老师",
        question=request.question,
    )
    print(f"Prompt 生成的消息: {messages}")
    print_result(model.invoke(messages))
