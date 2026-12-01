"""第 58 步：生产级 MCP 工具网关。"""

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from schemas import SyncChatRequest


@dataclass(frozen=True)
class ToolResult:
    tool_name: str
    status: str
    value: Any = None
    error: str | None = None


class MCPToolGateway:
    """在 MCP 工具真正执行前增加白名单、参数上限和超时。"""

    def __init__(self, allowed_tools: set[str], timeout_seconds: float = 2.0) -> None:
        self.allowed_tools = allowed_tools
        self.timeout_seconds = timeout_seconds

    async def call(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        handler: Callable[[dict[str, Any]], Awaitable[Any]],
    ) -> ToolResult:
        if tool_name not in self.allowed_tools:
            return ToolResult(tool_name, "forbidden", error="工具不在白名单")
        if len(arguments) > 20:
            return ToolResult(tool_name, "invalid", error="参数数量超限")
        try:
            value = await asyncio.wait_for(handler(arguments), self.timeout_seconds)
        except TimeoutError:
            return ToolResult(tool_name, "timeout", error="工具执行超时")
        except Exception as exc:  # noqa: BLE001 - 统一转换工具边界错误
            return ToolResult(tool_name, "failed", error=type(exc).__name__)
        return ToolResult(tool_name, "completed", value=value)


def run(model: Any, request: SyncChatRequest) -> None:
    del model
    print("\n=== 第 58 步：生产级 MCP 工具网关 ===")

    async def handler(arguments: dict[str, Any]) -> str:
        return f"工具结果：{arguments['question']}"

    result = asyncio.run(
        MCPToolGateway({"search_docs"}).call(
            "search_docs",
            {"question": request.question},
            handler,
        )
    )
    print(f"工具状态: {result.status} | {result.value}")

