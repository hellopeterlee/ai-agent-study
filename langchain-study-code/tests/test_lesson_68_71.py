"""第 68-71 步测试。"""

from lessons.lesson_68_double_texting import RunCoordinator
from lessons.lesson_69_tracing import TraceCollector, traced_call
from lessons.lesson_70_evaluation import evaluate_agent
from lessons.lesson_71_health_readiness import build_readiness_report


def test_double_texting_enqueue_promotes_next_run():
    coordinator = RunCoordinator()
    first = coordinator.submit("thread-1", "enqueue", "run-1")
    second = coordinator.submit("thread-1", "enqueue", "run-2")
    coordinator.finish("thread-1")
    assert first.status == "running"
    assert second.status == "running"
    assert coordinator.active["thread-1"].run_id == "run-2"


def test_trace_records_success_and_error_status():
    collector = TraceCollector()
    assert traced_call(collector, "ok", lambda: "done") == "done"
    assert collector.events[0].status == "ok"
    try:
        traced_call(collector, "bad", lambda: 1 / 0)
    except ZeroDivisionError:
        pass
    assert collector.events[-1].status == "error"


def test_evaluation_report_has_failures():
    report = evaluate_agent(lambda question: f"回答：{question}")
    assert report.total == 3
    assert report.passed == 0
    assert report.failures == ("runnable", "graph", "rag")


def test_readiness_requires_all_dependencies():
    ready = build_readiness_report(lambda: True, lambda: True)
    blocked = build_readiness_report(lambda: True, lambda: False)
    assert ready.ready is True
    assert blocked.ready is False
