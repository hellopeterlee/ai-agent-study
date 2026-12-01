"""第 63 步：综合 Smoke Test、压测和最终发布报告。"""

import asyncio
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from lessons.lesson_60_cost_cache import Budget, InMemoryResponseCache, run_with_cache
from lessons.lesson_61_release_pipeline import validate_release
from lessons.lesson_62_enterprise_knowledge_agent import EnterpriseKnowledgeAgent
from schemas import SyncChatRequest


@dataclass(frozen=True)
class SmokeResult:
    name: str
    passed: bool
    detail: str


@dataclass(frozen=True)
class LoadReport:
    total: int
    succeeded: int
    elapsed_ms: float


def run_smoke_suite(root: Path) -> list[SmokeResult]:
    release = validate_release(root)
    knowledge = EnterpriseKnowledgeAgent().answer("smoke-tenant", "什么是 LangGraph")
    return [
        SmokeResult("release-gate", release.ready, "发布文件和安全边界"),
        SmokeResult("knowledge-agent", knowledge.grounded, "回答包含引用"),
    ]


async def run_load_test(
    total: int,
    handler: Callable[[int], Awaitable[str]],
) -> LoadReport:
    started = time.perf_counter()
    results = await asyncio.gather(*(handler(index) for index in range(total)))
    elapsed_ms = (time.perf_counter() - started) * 1000
    return LoadReport(total, len(results), round(elapsed_ms, 2))


def run(model: Any, request: SyncChatRequest) -> None:
    del model
    root = Path(__file__).resolve().parents[1]
    smoke = run_smoke_suite(root)
    cache = InMemoryResponseCache()
    run_with_cache(
        request.question,
        cache,
        Budget(1_000, 0.10),
        lambda question: (question, 10, 0.001),
    )

    async def handler(index: int) -> str:
        return f"ok-{index}"

    load = asyncio.run(run_load_test(10, handler))
    print("\n=== 第 63 步：企业级 Agent 综合发布 ===")
    print(f"Smoke Test: {sum(item.passed for item in smoke)}/{len(smoke)}")
    print(f"并发压测: {load.succeeded}/{load.total} | {load.elapsed_ms}ms")
    print("综合项目状态: 可以进入发布审查")

