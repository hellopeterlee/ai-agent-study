"""第 39 步：为 Agent API 增加输入校验、限流和统一错误响应。"""

import time
from collections import defaultdict, deque
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from chat_model import create_model
from lessons.common import build_chain


class ApiChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2_000)


class RateLimiter:
    """单进程滑动窗口限流器，适合学习限流的基本算法。"""

    def __init__(self, max_requests: int, window_seconds: float) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str, now: float | None = None) -> bool:
        current_time = time.monotonic() if now is None else now
        records = self._requests[key]
        while records and current_time - records[0] >= self.window_seconds:
            records.popleft()
        if len(records) >= self.max_requests:
            return False
        records.append(current_time)
        return True


app = FastAPI(title="LangChain 生产 API 示例", version="0.1.0")
limiter = RateLimiter(max_requests=5, window_seconds=60)


def get_model() -> Any:
    return create_model()


@app.post("/lessons/39/chat")
def chat_endpoint(
    payload: ApiChatRequest,
    x_client_id: str = Header(default="anonymous"),
    model: Any = Depends(get_model),  # noqa: B008
) -> dict[str, str]:
    """返回统一 JSON，超过限流或业务失败时返回明确 HTTP 错误。"""

    if not limiter.allow(x_client_id):
        raise HTTPException(status_code=429, detail="请求过于频繁，请稍后再试")
    try:
        answer = build_chain(model).invoke(
            {"role": "LangChain 入门老师", "question": payload.question}
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail="模型服务暂时不可用") from exc
    return {"answer": str(answer)}


def run(model: Any, request: Any) -> None:
    """只演示限流算法，不在命令行重复调用真实 API。"""

    del model, request
    print("\n=== 第 39 步：生产 API 输入校验与限流 ===")
    demo_limiter = RateLimiter(max_requests=2, window_seconds=60)
    print(f"第 1 次请求: {'允许' if demo_limiter.allow('demo', now=0) else '拒绝'}")
    print(f"第 2 次请求: {'允许' if demo_limiter.allow('demo', now=1) else '拒绝'}")
    print(f"第 3 次请求: {'允许' if demo_limiter.allow('demo', now=2) else '拒绝'}")
    print("接口：POST /lessons/39/chat")
