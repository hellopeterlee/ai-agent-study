"""第 68 步：处理同一会话的并发提交和 Double Texting。"""

from dataclasses import dataclass, field
from typing import Any, Literal
from uuid import uuid4

from schemas import SyncChatRequest

DoubleTextingPolicy = Literal["enqueue", "reject", "interrupt", "rollback"]


@dataclass
class RunRecord:
    run_id: str
    thread_id: str
    status: str


@dataclass
class RunCoordinator:
    active: dict[str, RunRecord] = field(default_factory=dict)
    queued: list[RunRecord] = field(default_factory=list)

    def submit(
        self,
        thread_id: str,
        policy: DoubleTextingPolicy,
        run_id: str | None = None,
    ) -> RunRecord:
        record = RunRecord(run_id or uuid4().hex, thread_id, "running")
        current = self.active.get(thread_id)
        if current is None:
            self.active[thread_id] = record
            return record
        if policy == "enqueue":
            record.status = "queued"
            self.queued.append(record)
        elif policy == "reject":
            record.status = "rejected"
        elif policy == "interrupt":
            current.status = "interrupted"
            self.active[thread_id] = record
        else:
            current.status = "rolled_back"
            self.active[thread_id] = record
        return record

    def finish(self, thread_id: str) -> RunRecord | None:
        current = self.active.pop(thread_id, None)
        if current is None:
            return None
        waiting = next((item for item in self.queued if item.thread_id == thread_id), None)
        if waiting is not None:
            self.queued.remove(waiting)
            waiting.status = "running"
            self.active[thread_id] = waiting
        return current


def run(model: Any, request: SyncChatRequest) -> None:
    del model
    coordinator = RunCoordinator()
    first = coordinator.submit("conversation-1", "enqueue", "run-1")
    second = coordinator.submit("conversation-1", "enqueue", "run-2")
    coordinator.finish("conversation-1")
    print("\n=== 第 68 步：Double Texting 会话并发治理 ===")
    print(f"第一次运行: {first.run_id} | 第二次提交: {second.status}")
    print(f"排队后当前运行: {coordinator.active['conversation-1'].run_id}")
    print(f"问题摘要: {request.question[:40]}")
