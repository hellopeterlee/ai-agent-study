"""第 51 步：用 PostgreSQL Inbox/Outbox 保证事件可靠投递。"""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Literal
from uuid import uuid4

from psycopg import connect
from psycopg.types.json import Jsonb

from schemas import SyncChatRequest
from settings import get_settings

OutboxStatus = Literal["pending", "published"]
EventHandler = Callable[[str], None]
EventPublisher = Callable[["OutboxEvent"], None]


@dataclass
class OutboxEvent:
    """等待发送或已经发送的业务事件。"""

    event_id: str
    task_id: str
    event_type: str
    payload: dict[str, Any]
    status: OutboxStatus = "pending"


@dataclass
class InMemoryInboxOutbox:
    """离线测试使用的 Inbox/Outbox 实现。"""

    tasks: dict[str, str] = field(default_factory=dict)
    events: dict[str, OutboxEvent] = field(default_factory=dict)
    inbox: dict[tuple[str, str], str] = field(default_factory=dict)

    def submit_task(self, task_id: str, question: str) -> bool:
        """任务和 Outbox 事件在一次逻辑事务中写入，并且可以幂等重试。"""

        if task_id in self.tasks:
            return False
        self.tasks[task_id] = question
        event_id = f"task.created:{task_id}"
        self.events[event_id] = OutboxEvent(
            event_id=event_id,
            task_id=task_id,
            event_type="task.created",
            payload={"question": question},
        )
        return True

    def pending_outbox(self) -> list[OutboxEvent]:
        return [event for event in self.events.values() if event.status == "pending"]

    def relay_once(self, publisher: EventPublisher) -> OutboxEvent | None:
        pending = self.pending_outbox()
        if not pending:
            return None
        event = pending[0]
        publisher(event)
        event.status = "published"
        return event

    def consume_once(
        self,
        event: OutboxEvent,
        consumer: str,
        handler: EventHandler,
    ) -> bool:
        key = (event.event_id, consumer)
        status = self.inbox.get(key)
        if status in {"processing", "completed"}:
            return False
        self.inbox[key] = "processing"
        try:
            handler(event.task_id)
        except Exception:
            self.inbox[key] = "failed"
            raise
        self.inbox[key] = "completed"
        return True


class PostgresInboxOutbox:
    """使用 ServBay PostgreSQL 保存任务、Outbox 和 Inbox。"""

    def __init__(
        self,
        dsn: str,
        task_table: str = "langchain_lesson51_tasks",
        outbox_table: str = "langchain_lesson51_outbox",
        inbox_table: str = "langchain_lesson51_inbox",
    ) -> None:
        self.dsn = dsn
        self.task_table = task_table
        self.outbox_table = outbox_table
        self.inbox_table = inbox_table

    def setup(self) -> None:
        with connect(self.dsn) as connection:
            connection.execute(
                f"""
                CREATE TABLE IF NOT EXISTS {self.task_table} (
                    task_id TEXT PRIMARY KEY,
                    question TEXT NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            connection.execute(
                f"""
                CREATE TABLE IF NOT EXISTS {self.outbox_table} (
                    event_id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL REFERENCES {self.task_table}(task_id),
                    event_type TEXT NOT NULL,
                    payload JSONB NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    published_at TIMESTAMPTZ
                )
                """
            )
            connection.execute(
                f"""
                CREATE TABLE IF NOT EXISTS {self.inbox_table} (
                    event_id TEXT NOT NULL,
                    consumer TEXT NOT NULL,
                    status TEXT NOT NULL,
                    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (event_id, consumer)
                )
                """
            )

    def submit_task(self, task_id: str, question: str) -> bool:
        """在同一个 PostgreSQL 事务中写入业务表和 Outbox 表。"""

        event_id = f"task.created:{task_id}"
        with connect(self.dsn) as connection:
            inserted = connection.execute(
                f"""
                INSERT INTO {self.task_table} (task_id, question)
                VALUES (%s, %s)
                ON CONFLICT (task_id) DO NOTHING
                RETURNING task_id
                """,
                (task_id, question),
            ).fetchone()
            if inserted is None:
                return False
            connection.execute(
                f"""
                INSERT INTO {self.outbox_table}
                    (event_id, task_id, event_type, payload)
                VALUES (%s, %s, %s, %s)
                """,
                (
                    event_id,
                    task_id,
                    "task.created",
                    Jsonb({"question": question}),
                ),
            )
        return True

    def pending_outbox(self, limit: int = 10) -> list[OutboxEvent]:
        with connect(self.dsn) as connection:
            rows = connection.execute(
                f"""
                SELECT event_id, task_id, event_type, payload, status
                FROM {self.outbox_table}
                WHERE status = 'pending'
                ORDER BY created_at
                LIMIT %s
                """,
                (limit,),
            ).fetchall()
        return [
            OutboxEvent(
                event_id=row[0],
                task_id=row[1],
                event_type=row[2],
                payload=row[3] if isinstance(row[3], dict) else dict(row[3]),
                status=row[4],
            )
            for row in rows
        ]

    def relay_once(self, publisher: EventPublisher) -> OutboxEvent | None:
        pending = self.pending_outbox(limit=1)
        if not pending:
            return None
        event = pending[0]
        publisher(event)
        with connect(self.dsn) as connection:
            updated = connection.execute(
                f"""
                UPDATE {self.outbox_table}
                SET status = 'published', published_at = CURRENT_TIMESTAMP
                WHERE event_id = %s AND status = 'pending'
                """,
                (event.event_id,),
            )
        if updated.rowcount != 1:
            return None
        event.status = "published"
        return event

    def consume_once(
        self,
        event: OutboxEvent,
        consumer: str,
        handler: EventHandler,
    ) -> bool:
        with connect(self.dsn) as connection:
            inserted = connection.execute(
                f"""
                INSERT INTO {self.inbox_table} (event_id, consumer, status)
                VALUES (%s, %s, 'processing')
                ON CONFLICT (event_id, consumer) DO NOTHING
                RETURNING event_id
                """,
                (event.event_id, consumer),
            ).fetchone()
            if inserted is None:
                status = connection.execute(
                    f"""
                    SELECT status FROM {self.inbox_table}
                    WHERE event_id = %s AND consumer = %s
                    """,
                    (event.event_id, consumer),
                ).fetchone()
                if status is None or status[0] != "failed":
                    return False
                connection.execute(
                    f"""
                    UPDATE {self.inbox_table}
                    SET status = 'processing', updated_at = CURRENT_TIMESTAMP
                    WHERE event_id = %s AND consumer = %s
                    """,
                    (event.event_id, consumer),
                )
        try:
            handler(event.task_id)
        except Exception:
            with connect(self.dsn) as connection:
                connection.execute(
                    f"""
                    UPDATE {self.inbox_table}
                    SET status = 'failed', updated_at = CURRENT_TIMESTAMP
                    WHERE event_id = %s AND consumer = %s
                    """,
                    (event.event_id, consumer),
                )
            raise
        with connect(self.dsn) as connection:
            connection.execute(
                f"""
                UPDATE {self.inbox_table}
                SET status = 'completed', updated_at = CURRENT_TIMESTAMP
                WHERE event_id = %s AND consumer = %s
                """,
                (event.event_id, consumer),
            )
        return True


def _run_with_servbay(question: str) -> tuple[bool, bool]:
    from lessons.lesson_50_redis_streams import RedisEventBus

    settings = get_settings()
    repository = PostgresInboxOutbox(settings.postgres_dsn)
    repository.setup()
    stream = f"langchain:lesson51:events:{uuid4().hex}"
    redis_bus = RedisEventBus(
        settings.redis_url,
        stream=stream,
        group="lesson51-workers",
        consumer="worker-1",
    )
    redis_bus.ensure_group()
    task_id = str(uuid4())
    created = repository.submit_task(task_id, question)
    published = repository.relay_once(
        lambda event: redis_bus.publish(
            event.event_type,
            event.task_id,
            event.payload,
        )
    )
    if published is None:
        return created, False
    received = redis_bus.consume_once(
        lambda event: repository.consume_once(
            OutboxEvent(
                event_id=event.event_id,
                task_id=event.task_id,
                event_type=event.event_type,
                payload=event.payload,
                status="published",
            ),
            "worker-1",
            lambda task: print(f"Inbox 处理任务: {task}"),
        )
    )
    return created, received is not None


def run(model: Any, request: SyncChatRequest) -> None:
    """优先使用 ServBay，失败时用内存实现继续演示。"""

    del model
    print("\n=== 第 51 步：PostgreSQL Inbox/Outbox 模式 ===")
    try:
        created, consumed = _run_with_servbay(request.question)
        print("事件后端: ServBay PostgreSQL + Redis Streams")
    except Exception as exc:  # noqa: BLE001 - 课程演示需要保留离线降级路径
        print(f"ServBay 后端不可用，原因类型: {type(exc).__name__}")
        repository = InMemoryInboxOutbox()
        task_id = str(uuid4())
        created = repository.submit_task(task_id, request.question)
        event = repository.relay_once(lambda item: print(f"Outbox 发布事件: {item.event_id}"))
        consumed = event is not None and repository.consume_once(
            event,
            "worker-1",
            lambda task: print(f"Inbox 处理任务: {task}"),
        )
        print("事件后端: InMemoryInboxOutbox（降级演示）")
    print(f"任务写入成功: {'是' if created else '否'}")
    print(f"事件消费成功: {'是' if consumed else '否'}")
