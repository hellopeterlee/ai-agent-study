"""第 60-63 步测试。"""

import asyncio
from pathlib import Path

from lessons.lesson_60_cost_cache import Budget, InMemoryResponseCache, run_with_cache
from lessons.lesson_61_release_pipeline import validate_release
from lessons.lesson_62_enterprise_knowledge_agent import EnterpriseKnowledgeAgent
from lessons.lesson_63_capstone_release import run_load_test, run_smoke_suite


def test_cache_prevents_second_model_call():
    calls = 0

    def model_call(question):
        nonlocal calls
        calls += 1
        return "answer", 10, 0.01

    cache = InMemoryResponseCache()
    budget = Budget(100, 1.0)
    run_with_cache("q", cache, budget, model_call)
    _, hit = run_with_cache("q", cache, budget, model_call)
    assert hit is True
    assert calls == 1


def test_release_report_and_knowledge_agent():
    report = validate_release(Path(__file__).resolve().parents[1])
    answer = EnterpriseKnowledgeAgent().answer("tenant-a", "什么是 LangGraph")
    assert report.ready is True
    assert answer.grounded is True
    assert answer.citations


def test_capstone_smoke_and_load_test():
    root = Path(__file__).resolve().parents[1]
    smoke = run_smoke_suite(root)
    assert all(item.passed for item in smoke)

    async def handler(index):
        return str(index)

    report = asyncio.run(run_load_test(5, handler))
    assert report.succeeded == 5
