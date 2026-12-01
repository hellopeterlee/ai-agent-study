"""第 53 步：Agent Worker 的结构化日志和指标。"""

import json
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4

from schemas import SyncChatRequest


@dataclass
class ObservabilityRecorder:
    events: list[dict[str, Any]] = field(default_factory=list)
    counters: dict[str, int] = field(default_factory=dict)

    def record(self, event: str, **fields: Any) -> None:
        self.events.append({"event": event, **fields})
        self.counters[event] = self.counters.get(event, 0) + 1

    def json_lines(self) -> str:
        return "\n".join(json.dumps(item, ensure_ascii=False) for item in self.events)


def run_observed(
    question: str,
    handler: Callable[[str], str],
    recorder: ObservabilityRecorder,
) -> str:
    trace_id = uuid4().hex
    started = time.perf_counter()
    recorder.record("agent.started", trace_id=trace_id, question_length=len(question))
    try:
        answer = handler(question)
    except Exception as exc:
        recorder.record("agent.failed", trace_id=trace_id, error_type=type(exc).__name__)
        raise
    recorder.record(
        "agent.completed",
        trace_id=trace_id,
        latency_ms=round((time.perf_counter() - started) * 1000, 2),
        answer_length=len(answer),
    )
    return answer


def run(model: Any, request: SyncChatRequest) -> None:
    del model
    print("\n=== 第 53 步：Agent 可观测性 ===")
    recorder = ObservabilityRecorder()
    answer = run_observed(request.question, lambda q: f"已完成：{q}", recorder)
    print(f"回答: {answer}")
    print(f"指标: {recorder.counters}")
    print(f"结构化日志: {recorder.json_lines().splitlines()[-1]}")

