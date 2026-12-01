"""第 69 步：为 Agent 建立可读的 Trace 和 Span。"""

import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4

from schemas import SyncChatRequest


@dataclass(frozen=True)
class TraceEvent:
    trace_id: str
    span_name: str
    status: str
    duration_ms: float
    metadata: dict[str, Any]


@dataclass
class TraceCollector:
    events: list[TraceEvent] = field(default_factory=list)

    @contextmanager
    def span(self, span_name: str, metadata: dict[str, Any] | None = None) -> Iterator[str]:
        trace_id = uuid4().hex
        started = time.perf_counter()
        status = "ok"
        try:
            yield trace_id
        except Exception:
            status = "error"
            raise
        finally:
            self.events.append(
                TraceEvent(
                    trace_id=trace_id,
                    span_name=span_name,
                    status=status,
                    duration_ms=round((time.perf_counter() - started) * 1000, 2),
                    metadata=metadata or {},
                )
            )


def traced_call(collector: TraceCollector, name: str, fn: Callable[[], str]) -> str:
    with collector.span(name, {"component": "agent"}):
        return fn()


def run(model: Any, request: SyncChatRequest) -> None:
    del model
    collector = TraceCollector()
    with collector.span("agent.run", {"lesson": 69}):
        answer = traced_call(collector, "retrieval", lambda: f"资料：{request.question}")
    print("\n=== 第 69 步：Agent Trace 与 Span ===")
    print(f"回答: {answer}")
    print(f"Trace 事件数: {len(collector.events)}")
    for event in collector.events:
        print(f"Span: {event.span_name} | {event.status} | {event.duration_ms}ms")
