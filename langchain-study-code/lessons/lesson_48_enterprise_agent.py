"""第 48 步：组合认证、限流、安全和模型调用，形成综合服务。"""

from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from chat_model import create_model
from lessons.common import build_chain
from lessons.lesson_39_api_hardening import RateLimiter
from lessons.lesson_42_multitenant_auth import (
    TenantContext,
    authenticate,
    build_thread_id,
)
from lessons.lesson_45_prompt_injection import detect_prompt_injection


class EnterpriseChatRequest(BaseModel):
    conversation_id: str = Field(min_length=1, max_length=100)
    question: str = Field(min_length=1, max_length=2_000)


class EnterpriseAgentService:
    """综合服务边界：安全检查、模型调用和租户会话键集中管理。"""

    def __init__(self, model: Any, limiter: RateLimiter) -> None:
        self.model = model
        self.limiter = limiter

    def answer(self, context: TenantContext, conversation_id: str, question: str) -> dict[str, str]:
        if not self.limiter.allow(f"{context.tenant_id}:{context.user_id}"):
            raise HTTPException(status_code=429, detail="请求过于频繁")
        reasons = detect_prompt_injection(question)
        if reasons:
            raise HTTPException(status_code=400, detail="请求被安全策略拦截")
        answer = build_chain(self.model).invoke(
            {"role": "企业知识库助手", "question": question}
        )
        return {
            "thread_id": build_thread_id(context, conversation_id),
            "answer": str(answer),
        }


app = FastAPI(title="Enterprise Agent 示例", version="0.1.0")
limiter = RateLimiter(max_requests=5, window_seconds=60)


def get_context(x_api_key: str = Header(default="")) -> TenantContext:
    return authenticate(x_api_key)


def get_model() -> Any:
    return create_model()


@app.post("/api/agent/chat")
def chat_endpoint(
    payload: EnterpriseChatRequest,
    context: TenantContext = Depends(get_context),  # noqa: B008
    model: Any = Depends(get_model),  # noqa: B008
) -> dict[str, str]:
    return EnterpriseAgentService(model, limiter).answer(
        context,
        payload.conversation_id,
        payload.question,
    )


def run(model: Any, request: Any) -> None:
    """运行综合服务的一次安全请求。"""

    print("\n=== 第 48 步：企业级 Agent 综合项目 ===")
    context = authenticate("demo-key-a")
    result = EnterpriseAgentService(model, limiter).answer(
        context,
        "lesson-48",
        request.question,
    )
    print(f"会话: {result['thread_id']}")
    print(f"回答: {result['answer']}")
