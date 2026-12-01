"""第 74 步：测量 Agent 并发性能，并设置延迟和成本预算。"""

import asyncio
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from schemas import SyncChatRequest


@dataclass(frozen=True)
class PerformanceReport:
    total: int
    succeeded: int
    elapsed_ms: float
    estimated_cost: float


async def benchmark(
    total: int,
    handler: Callable[[int], Awaitable[tuple[str, float]]],
) -> PerformanceReport:
    started = time.perf_counter()
    results = await asyncio.gather(*(handler(index) for index in range(total)))
    elapsed_ms = (time.perf_counter() - started) * 1000
    return PerformanceReport(
        total=total,
        succeeded=len(results),
        elapsed_ms=round(elapsed_ms, 2),
        estimated_cost=round(sum(cost for _, cost in results), 4),
    )


def run(model: Any, request: SyncChatRequest) -> None:
    del model

    async def handler(index: int) -> tuple[str, float]:
        await asyncio.sleep(0)
        return f"ok-{index}-{request.question[:12]}", 0.001

    report = asyncio.run(benchmark(20, handler))
    print("\n=== 第 74 步：Agent 性能与成本基准 ===")
    print(f"并发结果: {report.succeeded}/{report.total}")
    print(f"耗时: {report.elapsed_ms}ms | 估算成本: {report.estimated_cost}")
    print("优化方向: 缓存、批处理、并发上限、模型路由和 Token 预算")
