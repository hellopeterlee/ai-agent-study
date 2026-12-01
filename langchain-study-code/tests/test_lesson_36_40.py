"""第 36-40 步配套测试。"""

from langchain_core.documents import Document

from lessons.lesson_36_grounded_rag import GroundedAnswer, validate_grounding
from lessons.lesson_37_budget_control import BudgetExceeded, UsageBudget
from lessons.lesson_39_api_hardening import RateLimiter
from lessons.lesson_40_release_gate import assess_release


def test_grounding_rejects_unknown_citation():
    answer = GroundedAnswer(
        answer="回答",
        citations=["unknown.md"],
        confidence=0.8,
    )
    errors = validate_grounding(
        answer,
        [Document(page_content="资料", metadata={"source": "known.md"})],
    )
    assert errors


def test_budget_limits_calls():
    budget = UsageBudget(max_calls=1)
    budget.reserve_call()
    try:
        budget.reserve_call()
    except BudgetExceeded:
        pass
    else:
        raise AssertionError("第二次调用应该被预算拒绝")


def test_rate_limiter_uses_sliding_window():
    limiter = RateLimiter(max_requests=2, window_seconds=10)
    assert limiter.allow("user", now=0)
    assert limiter.allow("user", now=1)
    assert not limiter.allow("user", now=2)
    assert limiter.allow("user", now=11)


def test_release_gate_requires_every_condition():
    assert assess_release(
        tests_passed=True,
        evaluation_average=0.9,
        safety_passed=True,
        configuration_present=True,
    ).ready
    assert not assess_release(
        tests_passed=True,
        evaluation_average=0.7,
        safety_passed=True,
        configuration_present=True,
    ).ready
