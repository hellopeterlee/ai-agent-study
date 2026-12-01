"""第 35 步：把 LangChain 流式输出封装成 FastAPI SSE 接口。"""

import json
from collections.abc import Iterator
from typing import Any

from fastapi import Depends, FastAPI, Query
from fastapi.responses import StreamingResponse

from chat_model import create_model
from lessons.common import build_chain
from schemas import SyncChatRequest

app = FastAPI(title="LangChain 学习项目 API", version="0.1.0")


def get_model() -> Any:
    """请求到来时才创建模型，避免导入 app 时立刻读取 API 配置。"""

    return create_model()


def stream_answer(model: Any, question: str) -> Iterator[str]:
    """将 LangChain 字符串 chunk 转成浏览器可以消费的 SSE 事件。"""

    chain = build_chain(model)
    for chunk in chain.stream(
        {"role": "LangChain 入门老师", "question": question}
    ):
        payload = json.dumps({"content": str(chunk)}, ensure_ascii=False)
        yield f"data: {payload}\n\n"
    yield "data: [DONE]\n\n"


@app.get("/lessons/35/stream")
def stream_endpoint(
    question: str = Query(min_length=1, max_length=2_000),
    model: Any = Depends(get_model),  # noqa: B008
) -> StreamingResponse:
    """通过 Server-Sent Events 逐块返回模型回答。"""

    return StreamingResponse(
        stream_answer(model, question),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


def run(model: Any, request: SyncChatRequest) -> None:
    """在命令行中观察同一套流式生成器。"""

    print("\n=== 第 35 步：FastAPI 流式 Agent 接口 ===")
    print("接口：GET /lessons/35/stream?question=...")
    for event in stream_answer(model, request.question):
        print(event.rstrip())
