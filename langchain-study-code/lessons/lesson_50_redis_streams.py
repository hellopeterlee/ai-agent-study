"""第 50 步：使用 Redis Streams 构建事件驱动的任务系统。"""

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Protocol
from uuid import uuid4

from redis import Redis
from redis.exceptions import ResponseError

from schemas import SyncChatRequest
from settings import get_settings


@dataclass(frozen=True)
class StreamEvent:
    """事件总线传递的最小事件结构。"""

    event_id: str
    event_type: str
    task_id: str
    payload: dict[str, Any]


EventHandler = Callable[[StreamEvent], None]


class EventBus(Protocol):
    """Redis Streams 和内存替身共同遵守的接口。"""

    def publish(
        self,
        event_type: str,
        task_id: str,
        payload: dict[str, Any],
    ) -> str: ...

    def consume_once(self, handler: EventHandler) -> StreamEvent | None: ...


@dataclass
class InMemoryEventBus:
    """离线测试用的事件总线。"""

    events: list[StreamEvent] = field(default_factory=list)
    acknowledged: list[str] = field(default_factory=list)
    _next_id: int = 1

    def publish(
        self,
        event_type: str,
        task_id: str,
        payload: dict[str, Any],
    ) -> str:
        event_id = f"{self._next_id}-0"
        self._next_id += 1
        self.events.append(StreamEvent(event_id, event_type, task_id, payload))
        return event_id

    def consume_once(self, handler: EventHandler) -> StreamEvent | None:
        if not self.events:
            return None
        event = self.events.pop(0)
        handler(event)
        self.acknowledged.append(event.event_id)
        return event


class RedisEventBus:
    """使用 ServBay Redis Streams 和 Consumer Group。"""

    def __init__(
        self,
        url: str,
        stream: str = "langchain:lesson50:events",
        group: str = "agent-workers",
        consumer: str = "worker-1",
    ) -> None:
        self.client = Redis.from_url(url, decode_responses=True)
        self.stream = stream
        self.group = group
        self.consumer = consumer

    def ping(self) -> bool:
        return bool(self.client.ping())

    def ensure_group(self) -> None:
        """创建消费组；重复运行时 BUSYGROUP 属于正常情况。"""

        try:
            self.client.xgroup_create(
                name=self.stream,
                groupname=self.group,
                id="0",
                mkstream=True,
            )
        except ResponseError as exc:
            if "BUSYGROUP" not in str(exc):
                raise

    def publish(
        self,
        event_type: str,
        task_id: str,
        payload: dict[str, Any],
    ) -> str:
        event_id = self.client.xadd(
            self.stream,
            {
                "event_type": event_type,
                "task_id": task_id,
                "payload": json.dumps(payload, ensure_ascii=False),
            },
            maxlen=1_000,
            approximate=True,
        )
        return str(event_id)

    def consume_once(self, handler: EventHandler) -> StreamEvent | None:
        messages = self.client.xreadgroup(
            groupname=self.group,
            consumername=self.consumer,
            streams={self.stream: ">"},
            count=1,
            block=1_000,
        )
        if not messages:
            return None

        _, entries = messages[0]
        message_id, fields = entries[0]
        event = StreamEvent(
            event_id=str(message_id),
            event_type=str(fields["event_type"]),
            task_id=str(fields["task_id"]),
            payload=json.loads(str(fields["payload"])),
        )
        handler(event)
        self.client.xack(self.stream, self.group, message_id)
        return event


def run(model: Any, request: SyncChatRequest) -> None:
    """优先使用 ServBay Redis，失败时用内存事件总线继续演示。"""

    del model
    print("\n=== 第 50 步：Redis Streams 事件驱动 ===")
    task_id = str(uuid4())
    stream = f"langchain:lesson50:events:{uuid4().hex}"
    try:
        redis_bus = RedisEventBus(get_settings().redis_url, stream=stream)
        redis_bus.ensure_group()
        bus: EventBus = redis_bus
        backend = "ServBay Redis Streams"
    except Exception as exc:  # noqa: BLE001 - 课程演示需要保留离线降级路径
        print(f"Redis Streams 不可用，原因类型: {type(exc).__name__}")
        bus = InMemoryEventBus()
        backend = "InMemoryEventBus（降级演示）"

    event_id = bus.publish(
        "task.created",
        task_id,
        {"question": request.question},
    )
    processed = bus.consume_once(
        lambda event: print(
            f"Worker 收到事件: {event.event_type} | task_id: {event.task_id}"
        )
    )
    print(f"事件后端: {backend}")
    print(f"发布事件: {event_id}")
    print(f"消费并确认: {'成功' if processed else '没有事件'}")
