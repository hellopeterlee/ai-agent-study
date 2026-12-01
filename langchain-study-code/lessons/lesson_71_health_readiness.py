"""第 71 步：实现 Agent Server 风格的健康检查和就绪门禁。"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from psycopg import connect
from redis import Redis

from schemas import SyncChatRequest
from settings import get_settings


@dataclass(frozen=True)
class HealthCheck:
    name: str
    ok: bool
    detail: str


@dataclass(frozen=True)
class ReadinessReport:
    ready: bool
    checks: tuple[HealthCheck, ...]


def build_readiness_report(
    redis_check: Callable[[], bool],
    postgres_check: Callable[[], bool],
) -> ReadinessReport:
    checks = (
        HealthCheck("redis", redis_check(), "队列与缓存连接正常"),
        HealthCheck("postgres", postgres_check(), "任务与检查点数据库连接正常"),
    )
    return ReadinessReport(all(item.ok for item in checks), checks)


def _redis_check() -> bool:
    return bool(Redis.from_url(get_settings().redis_url).ping())


def _postgres_check() -> bool:
    with connect(get_settings().postgres_dsn) as connection:
        connection.execute("SELECT 1")
    return True


def _safe_check(check: Callable[[], bool]) -> bool:
    try:
        return check()
    except Exception:  # noqa: BLE001 - 健康检查必须转换为失败状态
        return False


def run(model: Any, request: SyncChatRequest) -> None:
    del model
    report = build_readiness_report(
        lambda: _safe_check(_redis_check),
        lambda: _safe_check(_postgres_check),
    )
    print("\n=== 第 71 步：Agent Server 健康检查 ===")
    print(f"就绪状态: {'ready' if report.ready else 'not-ready'}")
    for item in report.checks:
        print(f"{item.name}: {'ok' if item.ok else 'failed'} | {item.detail}")
    print(f"请求摘要: {request.question[:40]}")
