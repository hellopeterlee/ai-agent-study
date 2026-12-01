"""第 37 步：控制 Agent 的调用次数、Token 和成本预算。"""

from dataclasses import dataclass
from typing import Any

from langchain_core.messages import HumanMessage

from schemas import SyncChatRequest


class BudgetExceeded(RuntimeError):
    """模型调用超出预算时抛出的异常。"""


@dataclass
class UsageBudget:
    """一个简单的请求级预算。"""

    max_calls: int = 3
    max_tokens: int = 4_000
    calls: int = 0
    tokens: int = 0

    def reserve_call(self) -> None:
        if self.calls >= self.max_calls:
            raise BudgetExceeded(f"调用次数已达到上限 {self.max_calls}")
        self.calls += 1

    def record_response(self, response: Any) -> int:
        usage = getattr(response, "usage_metadata", None) or {}
        used_tokens = int(usage.get("total_tokens", 0))
        if used_tokens <= 0:
            used_tokens = max(1, len(str(getattr(response, "content", ""))) // 4)
        self.tokens += used_tokens
        if self.tokens > self.max_tokens:
            raise BudgetExceeded(f"Token 预算已超过 {self.max_tokens}")
        return used_tokens


def invoke_with_budget(model: Any, messages: list[Any], budget: UsageBudget) -> Any:
    """在模型调用前后分别检查调用次数和 Token 使用量。"""

    budget.reserve_call()
    response = model.invoke(messages)
    budget.record_response(response)
    return response


def run(model: Any, request: SyncChatRequest) -> None:
    """运行一次受预算保护的模型调用。"""

    print("\n=== 第 37 步：Agent 调用预算 ===")
    budget = UsageBudget(max_calls=2, max_tokens=2_000)
    response = invoke_with_budget(
        model,
        [HumanMessage(content=request.question)],
        budget,
    )
    print(f"模型回答: {response.content}")
    print(f"本次调用: {budget.calls} 次，估算 Token: {budget.tokens}")
    print("预算策略：先限制调用次数，再限制 Token，超出后安全停止")
