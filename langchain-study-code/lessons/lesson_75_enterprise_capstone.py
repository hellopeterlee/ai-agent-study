"""第 75 步：综合安全、评测、健康和性能的企业 Agent 发布审查。"""

import asyncio
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from lessons.lesson_70_evaluation import evaluate_agent
from lessons.lesson_71_health_readiness import build_readiness_report
from lessons.lesson_72_mcp_authorization import AccessToken, MCPAuthorizer
from lessons.lesson_73_security_red_team import run_security_audit
from lessons.lesson_74_performance_budget import benchmark
from schemas import SyncChatRequest


@dataclass(frozen=True)
class CapstoneReport:
    authorization: bool
    security: bool
    evaluation: bool
    readiness: bool
    performance: bool

    @property
    def ready(self) -> bool:
        return all((self.authorization, self.security, self.evaluation, self.readiness, self.performance))


def run_release_review(
    redis_check: Callable[[], bool],
    postgres_check: Callable[[], bool],
) -> CapstoneReport:
    authorizer = MCPAuthorizer({"private_docs": "docs:read"})
    token = AccessToken("release-user", frozenset({"docs:read"}), 4_102_444_800)
    authorization = authorizer.authorize("private_docs", token).allowed
    security = run_security_audit().passed == run_security_audit().total
    evaluation = evaluate_agent(
        lambda question: f"Runnable 链、LangGraph 节点和 RAG 检索：{question}"
    ).score == 1.0
    readiness = build_readiness_report(redis_check, postgres_check).ready

    async def handler(index: int) -> tuple[str, float]:
        return f"ok-{index}", 0.001

    performance = asyncio.run(benchmark(5, handler)).succeeded == 5
    return CapstoneReport(authorization, security, evaluation, readiness, performance)


def run(model: Any, request: SyncChatRequest) -> None:
    del model
    report = run_release_review(lambda: True, lambda: True)
    print("\n=== 第 75 步：企业级 Agent 综合发布审查 ===")
    print(f"授权: {'通过' if report.authorization else '失败'}")
    print(f"安全: {'通过' if report.security else '失败'}")
    print(f"评测: {'通过' if report.evaluation else '失败'}")
    print(f"就绪: {'通过' if report.readiness else '失败'}")
    print(f"性能: {'通过' if report.performance else '失败'}")
    print(f"最终发布结论: {'可以发布' if report.ready else '阻断发布'}")
    print(f"请求摘要: {request.question[:40]}")
