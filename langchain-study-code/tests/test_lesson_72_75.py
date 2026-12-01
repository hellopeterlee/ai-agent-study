"""第 72-75 步测试。"""

import asyncio

from lessons.lesson_72_mcp_authorization import AccessToken, MCPAuthorizer
from lessons.lesson_73_security_red_team import run_security_audit
from lessons.lesson_74_performance_budget import benchmark
from lessons.lesson_75_enterprise_capstone import run_release_review


def test_mcp_authorization_requires_scope():
    authorizer = MCPAuthorizer({"private": "docs:read"})
    token = AccessToken("user", frozenset({"profile:read"}), 4_102_444_800)
    assert authorizer.authorize("private", token).reason == "insufficient-scope"
    assert authorizer.authorize("public", None).allowed is True


def test_security_red_team_cases_pass():
    report = run_security_audit()
    assert report.passed == report.total == 2


def test_performance_benchmark_and_capstone():
    async def handler(index):
        return str(index), 0.01

    performance = asyncio.run(benchmark(3, handler))
    assert performance.succeeded == 3
    report = run_release_review(lambda: True, lambda: True)
    assert report.ready is True

