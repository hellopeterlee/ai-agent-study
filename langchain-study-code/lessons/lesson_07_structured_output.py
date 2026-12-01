"""第 7 步：结构化输出。"""

from typing import Any

from schemas import SyncChatRequest

from .common import build_study_note_chain


def run(model: Any, request: SyncChatRequest) -> None:
    """让模型按照 Pydantic 模型返回结构化数据。"""

    print("\n=== 第 7 步：结构化输出 ===")
    print("核心概念：with_structured_output(PydanticModel)")
    note = build_study_note_chain(model).invoke({"question": request.question})
    print(f"返回类型: {type(note).__name__}")
    print(note.model_dump_json(indent=2, ensure_ascii=False))
