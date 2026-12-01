"""第 52-55 步测试。"""

import asyncio

from fastapi.testclient import TestClient

from lessons.lesson_52_retry_dead_letter import InMemoryRetryWorker, RetryMessage
from lessons.lesson_53_observability import ObservabilityRecorder, run_observed
from lessons.lesson_54_long_task_api import app
from lessons.lesson_55_scheduler import Job, execute_jobs


def test_retry_worker_moves_failed_message_to_dead_letter():
    worker = InMemoryRetryWorker(max_attempts=2)
    worker.submit(RetryMessage("m1", "t1", {}))
    assert worker.process_once(lambda message: (_ for _ in ()).throw(RuntimeError())) == "retry"
    assert worker.process_once(lambda message: (_ for _ in ()).throw(RuntimeError())) == "dead-letter"
    assert len(worker.dead_letters) == 1


def test_observability_records_start_and_completion():
    recorder = ObservabilityRecorder()
    assert run_observed("你好", lambda question: question, recorder) == "你好"
    assert recorder.counters == {"agent.started": 1, "agent.completed": 1}


def test_long_task_api_supports_init_step_poll_and_cancel():
    client = TestClient(app)
    response = client.post("/lessons/54/tasks", json={"question": "生成报告"})
    assert response.status_code == 202
    task_id = response.json()["task_id"]
    assert client.post(f"/lessons/54/tasks/{task_id}/step").status_code == 200
    assert client.post(f"/lessons/54/tasks/{task_id}/cancel").json()["status"] == "cancelled"


def test_scheduler_orders_jobs_and_handles_timeout():
    async def handler(job: Job) -> str:
        if job.job_id == "slow":
            await asyncio.sleep(0.05)
        return job.job_id

    results = asyncio.run(
        execute_jobs(
            [Job("slow", 1, 0.01), Job("fast", 10, 1)],
            handler,
            concurrency=2,
        )
    )
    assert [item.job_id for item in results] == ["fast", "slow"]
    assert [item.status for item in results] == ["completed", "timeout"]
