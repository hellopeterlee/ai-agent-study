"""第 66 步：用 Task 边界和幂等键避免恢复时重复副作用。"""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from schemas import SyncChatRequest


@dataclass(frozen=True)
class TaskResult:
    task_id: str
    value: str
    replayed: bool


@dataclass
class TaskLedger:
    """生产环境可以把 completed 替换成 PostgreSQL 唯一键表。"""

    completed: dict[str, str] = field(default_factory=dict)

    def run_once(self, task_id: str, effect: Callable[[], str]) -> TaskResult:
        previous = self.completed.get(task_id)
        if previous is not None:
            return TaskResult(task_id, previous, True)
        value = effect()
        self.completed[task_id] = value
        return TaskResult(task_id, value, False)


def run(model: Any, request: SyncChatRequest) -> None:
    del model
    ledger = TaskLedger()
    calls = 0

    def side_effect() -> str:
        nonlocal calls
        calls += 1
        return f"已写入外部系统：{request.question}"

    first = ledger.run_once("lesson-66-demo", side_effect)
    second = ledger.run_once("lesson-66-demo", side_effect)
    print("\n=== 第 66 步：Task 边界与幂等执行 ===")
    print(f"第一次 replayed: {first.replayed} | 第二次 replayed: {second.replayed}")
    print(f"外部副作用实际执行次数: {calls}")
