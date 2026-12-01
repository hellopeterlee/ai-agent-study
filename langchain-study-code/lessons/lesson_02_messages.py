"""第 2 步：使用消息对象。"""

from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

from schemas import SyncChatRequest

from .common import print_result


def run(model: Any, request: SyncChatRequest) -> None:
    """用消息对象表达角色和内容。"""

    print("\n=== 第 2 步：使用消息对象 ===")
    print("核心概念：SystemMessage 负责规则，HumanMessage 负责用户输入")
    messages = [
        SystemMessage(
            content="你是一位耐心的 Python 老师，请用初学者能听懂的方式回答。"
        ),
        HumanMessage(content=request.question),
    ]
    print_result(model.invoke(messages))
