"""第 42 步：实现多租户认证和会话隔离。"""

from dataclasses import dataclass
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from chat_model import create_model
from lessons.common import build_chain


@dataclass(frozen=True)
class TenantContext:
    tenant_id: str
    user_id: str
    scopes: frozenset[str]


API_KEYS = {
    "demo-key-a": TenantContext("tenant-a", "user-a", frozenset({"chat"})),
    "demo-key-b": TenantContext("tenant-b", "user-b", frozenset({"chat"})),
}


def authenticate(api_key: str) -> TenantContext:
    """将 API Key 映射到租户上下文；生产环境应使用真实身份服务。"""

    context = API_KEYS.get(api_key)
    if context is None:
        raise HTTPException(status_code=401, detail="API Key 无效")
    return context


def build_thread_id(context: TenantContext, conversation_id: str) -> str:
    """把租户和用户放入会话键，避免不同租户共享记忆。"""

    return f"{context.tenant_id}:{context.user_id}:{conversation_id}"


class TenantChatRequest(BaseModel):
    conversation_id: str = Field(min_length=1, max_length=100)
    question: str = Field(min_length=1, max_length=2_000)


app = FastAPI(title="LangChain 多租户示例", version="0.1.0")


def get_tenant_context(x_api_key: str = Header(default="")) -> TenantContext:
    return authenticate(x_api_key)


def get_model() -> Any:
    return create_model()


@app.post("/lessons/42/chat")
def chat_endpoint(
    payload: TenantChatRequest,
    context: TenantContext = Depends(get_tenant_context),  # noqa: B008
    model: Any = Depends(get_model),  # noqa: B008
) -> dict[str, str]:
    if "chat" not in context.scopes:
        raise HTTPException(status_code=403, detail="当前租户没有 chat 权限")
    answer = build_chain(model).invoke(
        {"role": "LangChain 入门老师", "question": payload.question}
    )
    return {
        "thread_id": build_thread_id(context, payload.conversation_id),
        "answer": str(answer),
    }


def run(model: Any, request: Any) -> None:
    """演示两个租户即使使用同一个 conversation_id，也会得到不同会话键。"""

    del model, request
    print("\n=== 第 42 步：多租户认证与权限隔离 ===")
    for key in ("demo-key-a", "demo-key-b"):
        context = authenticate(key)
        print(build_thread_id(context, "conversation-1"))
    print("接口：POST /lessons/42/chat，使用 X-API-Key 区分租户")
