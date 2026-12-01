"""第 55 步：优先级、并发和超时控制。"""

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any, Literal

from schemas import SyncChatRequest

JobStatus = Literal["completed", "timeout", "failed"]


@dataclass(frozen=True)
class Job:
    job_id: str
    priority: int
    timeout_seconds: float = 1.0


@dataclass(frozen=True)
class JobResult:
    job_id: str
    status: JobStatus
    value: str | None = None


async def execute_jobs(
    jobs: list[Job],
    handler: Callable[[Job], Awaitable[str]],
    concurrency: int = 2,
) -> list[JobResult]:
    semaphore = asyncio.Semaphore(concurrency)

    async def execute(job: Job) -> JobResult:
        async with semaphore:
            try:
                value = await asyncio.wait_for(handler(job), job.timeout_seconds)
            except TimeoutError:
                return JobResult(job.job_id, "timeout")
            except Exception:  # noqa: BLE001 - 单个任务失败不应中断批次
                return JobResult(job.job_id, "failed")
            return JobResult(job.job_id, "completed", value)

    ordered = sorted(jobs, key=lambda item: item.priority, reverse=True)
    return list(await asyncio.gather(*(execute(job) for job in ordered)))


def run(model: Any, request: SyncChatRequest) -> None:
    del model
    print("\n=== 第 55 步：任务优先级、并发和超时 ===")

    async def handler(job: Job) -> str:
        await asyncio.sleep(0.01)
        return f"{job.job_id}: {request.question}"

    jobs = [Job("normal", 1), Job("urgent", 10)]
    results = asyncio.run(execute_jobs(jobs, handler, concurrency=2))
    print(f"执行顺序: {[item.job_id for item in results]}")
    print(f"结果: {[item.status for item in results]}")

