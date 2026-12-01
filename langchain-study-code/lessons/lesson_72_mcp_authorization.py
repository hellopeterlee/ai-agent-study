"""第 72 步：为 MCP 工具增加 OAuth 风格的授权判断。"""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from schemas import SyncChatRequest


@dataclass(frozen=True)
class AccessToken:
    subject: str
    scopes: frozenset[str]
    expires_at: int


@dataclass(frozen=True)
class AuthorizationDecision:
    allowed: bool
    reason: str
    subject: str | None = None


class MCPAuthorizer:
    def __init__(self, protected_tools: dict[str, str]) -> None:
        self.protected_tools = protected_tools

    def authorize(
        self,
        tool_name: str,
        token: AccessToken | None,
    ) -> AuthorizationDecision:
        required_scope = self.protected_tools.get(tool_name)
        if required_scope is None:
            return AuthorizationDecision(True, "public-tool")
        if token is None:
            return AuthorizationDecision(False, "missing-token")
        now = int(datetime.now(UTC).timestamp())
        if token.expires_at <= now:
            return AuthorizationDecision(False, "expired-token", token.subject)
        if required_scope not in token.scopes:
            return AuthorizationDecision(False, "insufficient-scope", token.subject)
        return AuthorizationDecision(True, "authorized", token.subject)


def run(model: Any, request: SyncChatRequest) -> None:
    del model
    authorizer = MCPAuthorizer({"search_private_docs": "docs:read"})
    token = AccessToken("demo-user", frozenset({"docs:read"}), 4_102_444_800)
    decision = authorizer.authorize("search_private_docs", token)
    print("\n=== 第 72 步：MCP OAuth 风格授权 ===")
    print(f"工具: search_private_docs | 允许: {decision.allowed}")
    print(f"原因: {decision.reason} | subject: {decision.subject}")
    print(f"请求摘要: {request.question[:40]}")
