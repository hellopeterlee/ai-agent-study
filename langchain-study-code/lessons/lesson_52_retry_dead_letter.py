"""第 52 步：事件失败重试和死信队列。"""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4

from redis import Redis

from schemas import SyncChatRequest
from settings import get_settings


@dataclass
class RetryMessage:
    message_id: str
    task_id: str
    payload: dict[str, Any]
    attempts: int = 0


@dataclass
class InMemoryRetryWorker:
    """离线测试用的重试 Worker。"""

    max_attempts: int = 3
    pending: list[RetryMessage] = field(default_factory=list)
    dead_letters: list[RetryMessage] = field(default_factory=list)

    def submit(self, message: RetryMessage) -> None:
        self.pending.append(message)

    def process_once(self, handler: Callable[[RetryMessage], None]) -> str | None:
        if not self.pending:
            return None
        message = self.pending.pop(0)
        message.attempts += 1
        try:
            handler(message)
        except Exception:  # noqa: BLE001 - 失败消息需要进入重试或死信
            if message.attempts >= self.max_attempts:
                self.dead_letters.append(message)
                return "dead-letter"
            self.pending.append(message)
            return "retry"
        return "completed"


class RedisDeadLetterStore:
    """把失败事件写入 ServBay Redis 的死信 Stream。"""

    def __init__(self, url: str, stream: str = "langchain:lesson52:dead-letter") -> None:
        self.client = Redis.from_url(url, decode_responses=True)
        self.stream = stream

    def ping(self) -> bool:
        return bool(self.client.ping())

    def append(self, message: RetryMessage) -> str:
        return str(
            self.client.xadd(
                self.stream,
                {
                    "message_id": message.message_id,
                    "task_id": message.task_id,
                    "attempts": str(message.attempts),
                },
                maxlen=1_000,
                approximate=True,
            )
        )


def run(model: Any, request: SyncChatRequest) -> None:
    del model
    print("\n=== 第 52 步：失败重试与死信队列 ===")
    worker = InMemoryRetryWorker(max_attempts=3)
    worker.submit(RetryMessage(str(uuid4()), "task-52", {"question": request.question}))
    outcomes = []

    def flaky_handler(message: RetryMessage) -> None:
        if message.attempts < 3:
            raise RuntimeError("模拟临时故障")

    while worker.pending:
        outcomes.append(worker.process_once(flaky_handler))
    print(f"重试轨迹: {outcomes}")
    try:
        dead_letter = RedisDeadLetterStore(get_settings().redis_url)
        dead_letter.ping()
        print("死信后端: ServBay Redis Stream")
    except Exception as exc:  # noqa: BLE001 - 课程演示保留离线路径
        print(f"死信后端不可用，原因类型: {type(exc).__name__}")
    print(f"最终状态: {outcomes[-1] if outcomes else '无消息'}")

