"""第 54 步：用 Init/Step/Poll/Cancel 暴露长任务 API。"""

from dataclasses import dataclass, field
from typing import Any, Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from schemas import SyncChatRequest

TaskStatus = Literal["queued", "running", "completed", "cancelled"]


@dataclass
class LongTask:
    task_id: str
    question: str
    status: TaskStatus = "queued"
    step: int = 0
    total_steps: int = 3
    result: str | None = None


@dataclass
class LongTaskManager:
    tasks: dict[str, LongTask] = field(default_factory=dict)

    def init(self, question: str) -> LongTask:
        task = LongTask(str(uuid4()), question)
        self.tasks[task.task_id] = task
        return task

    def get(self, task_id: str) -> LongTask:
        task = self.tasks.get(task_id)
        if task is None:
            raise KeyError(task_id)
        return task

    def step(self, task_id: str) -> LongTask:
        task = self.get(task_id)
        if task.status == "cancelled":
            return task
        task.status = "running"
        task.step = min(task.step + 1, task.total_steps)
        if task.step == task.total_steps:
            task.status = "completed"
            task.result = f"已完成：{task.question}"
        return task

    def cancel(self, task_id: str) -> LongTask:
        task = self.get(task_id)
        if task.status not in {"completed", "cancelled"}:
            task.status = "cancelled"
        return task


class TaskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2_000)


manager = LongTaskManager()
app = FastAPI(title="LangChain 长任务 API", version="0.1.0")


def serialize(task: LongTask) -> dict[str, Any]:
    return task.__dict__.copy()


@app.post("/lessons/54/tasks", status_code=202)
def init_task(payload: TaskRequest) -> dict[str, Any]:
    return serialize(manager.init(payload.question))


@app.post("/lessons/54/tasks/{task_id}/step")
def run_step(task_id: str) -> dict[str, Any]:
    try:
        return serialize(manager.step(task_id))
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="任务不存在") from exc


@app.get("/lessons/54/tasks/{task_id}")
def poll_task(task_id: str) -> dict[str, Any]:
    try:
        return serialize(manager.get(task_id))
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="任务不存在") from exc


@app.post("/lessons/54/tasks/{task_id}/cancel")
def cancel_task(task_id: str) -> dict[str, Any]:
    try:
        return serialize(manager.cancel(task_id))
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="任务不存在") from exc


def run(model: Any, request: SyncChatRequest) -> None:
    del model
    print("\n=== 第 54 步：长任务 Init/Step/Poll/Cancel API ===")
    task = manager.init(request.question)
    manager.step(task.task_id)
    print(f"Init 返回: {task.task_id}")
    print(f"Poll 状态: {manager.get(task.task_id).status}")
    print("接口: POST /lessons/54/tasks，GET /lessons/54/tasks/{task_id}")

