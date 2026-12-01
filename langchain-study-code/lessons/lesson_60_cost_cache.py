"""第 60 步：缓存、Token 预算和成本控制。"""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from redis import Redis

from schemas import SyncChatRequest
from settings import get_settings


@dataclass
class Budget:
    max_tokens: int
    max_cost: float
    used_tokens: int = 0
    used_cost: float = 0.0

    def allow(self, tokens: int, cost: float) -> bool:
        return (
            self.used_tokens + tokens <= self.max_tokens
            and self.used_cost + cost <= self.max_cost
        )

    def consume(self, tokens: int, cost: float) -> None:
        self.used_tokens += tokens
        self.used_cost += cost


@dataclass
class InMemoryResponseCache:
    values: dict[str, str] = field(default_factory=dict)

    def get(self, key: str) -> str | None:
        return self.values.get(key)

    def set(self, key: str, value: str) -> None:
        self.values[key] = value


class RedisResponseCache:
    def __init__(self, url: str, prefix: str = "langchain:lesson60:") -> None:
        self.client = Redis.from_url(url, decode_responses=True)
        self.prefix = prefix

    def ping(self) -> bool:
        return bool(self.client.ping())

    def get(self, key: str) -> str | None:
        return self.client.get(self.prefix + key)

    def set(self, key: str, value: str) -> None:
        self.client.set(self.prefix + key, value, ex=600)


def run_with_cache(
    question: str,
    cache: Any,
    budget: Budget,
    model_call: Callable[[str], tuple[str, int, float]],
) -> tuple[str, bool]:
    cached = cache.get(question)
    if cached is not None:
        return cached, True
    answer, tokens, cost = model_call(question)
    if not budget.allow(tokens, cost):
        raise RuntimeError("超出模型预算")
    budget.consume(tokens, cost)
    cache.set(question, answer)
    return answer, False


def run(model: Any, request: SyncChatRequest) -> None:
    del model
    print("\n=== 第 60 步：缓存、Token 预算和成本控制 ===")
    cache: Any = InMemoryResponseCache()
    try:
        redis_cache = RedisResponseCache(get_settings().redis_url)
        redis_cache.ping()
        cache = redis_cache
        backend = "ServBay Redis"
    except Exception as exc:  # noqa: BLE001 - 课程演示保留离线路径
        print(f"Redis 缓存不可用，原因类型: {type(exc).__name__}")
        backend = "InMemoryResponseCache"
    budget = Budget(max_tokens=1_000, max_cost=0.10)
    call = lambda question: (f"缓存回答：{question}", 100, 0.01)
    first, first_hit = run_with_cache(request.question, cache, budget, call)
    second, second_hit = run_with_cache(request.question, cache, budget, call)
    print(f"缓存后端: {backend}")
    print(f"第一次命中: {first_hit} | 第二次命中: {second_hit}")
    print(f"回答一致: {first == second} | 已用 Token: {budget.used_tokens}")

