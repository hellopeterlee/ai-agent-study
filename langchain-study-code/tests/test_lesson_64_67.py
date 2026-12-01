"""第 64-67 步测试。"""

from langgraph.checkpoint.memory import InMemorySaver

from lessons.lesson_64_long_term_memory import (
    InMemoryLongTermMemoryStore,
    MemoryRecord,
)
from lessons.lesson_65_subgraph import build_enterprise_graph
from lessons.lesson_66_task_idempotency import TaskLedger
from lessons.lesson_67_human_approval import pause_and_resume


def test_long_term_memory_is_scoped_by_tenant_and_user():
    store = InMemoryLongTermMemoryStore()
    store.put(MemoryRecord("tenant-a", "user-a", "goal", "A"))
    assert store.get("tenant-a", "user-a", "goal").content == "A"
    assert store.get("tenant-b", "user-a", "goal") is None


def test_subgraph_returns_facts_to_parent_graph():
    result = build_enterprise_graph().invoke({"question": "什么是 Subgraph"})
    assert len(result["facts"]) == 2
    assert "Subgraph" in result["answer"]


def test_task_ledger_replays_without_duplicate_side_effect():
    calls = 0

    def effect():
        nonlocal calls
        calls += 1
        return "done"

    ledger = TaskLedger()
    first = ledger.run_once("task-1", effect)
    second = ledger.run_once("task-1", effect)
    assert first.replayed is False
    assert second.replayed is True
    assert calls == 1


def test_human_approval_resumes_after_interrupt():
    paused, resumed = pause_and_resume(InMemorySaver(), "发送通知")
    assert "__interrupt__" in paused
    assert resumed["status"] == "completed"
