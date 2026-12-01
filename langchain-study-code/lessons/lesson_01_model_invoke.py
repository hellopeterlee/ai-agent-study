"""第 1 步：直接调用模型。"""

from typing import Any

from schemas import SyncChatRequest

from .common import print_result


def run(model: Any, request: SyncChatRequest) -> None:
    """理解最小调用闭环。"""

    print("\n=== 第 1 步：直接调用模型 ===")
    print("核心概念：model.invoke(字符串) -> AIMessage")
    print_result(model.invoke(request.question))
