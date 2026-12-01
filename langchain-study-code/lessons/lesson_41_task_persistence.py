"""第 41 步：用 Redis 队列和 PostgreSQL 状态表实现任务持久化。"""

from dataclasses import dataclass, field
from typing import Any, Literal, Protocol
from uuid import uuid4

from psycopg import connect
from redis import Redis

from schemas import SyncChatRequest
from settings import Settings, get_settings

TaskStatus = Literal["queued", "running", "completed", "failed"]


@dataclass
class TaskRecord:
    """一个任务的最小持久化字段。"""

    task_id: str
    tenant_id: str
    question: str
    status: TaskStatus = "queued"
    result: str | None = None
    error: str | None = None


class TaskStore(Protocol):
    """任务状态仓储协议；内存和 PostgreSQL 都可以实现它。"""

    def save(self, record: TaskRecord) -> None: ...

    def get(self, task_id: str) -> TaskRecord | None: ...


class TaskQueue(Protocol):
    """任务队列协议；内存队列和 Redis 都可以实现它。"""

    def enqueue(self, task_id: str) -> None: ...

    def dequeue(self) -> str | None: ...


@dataclass
class InMemoryTaskStore:
    """离线测试使用的内存仓储。"""

    records: dict[str, TaskRecord] = field(default_factory=dict)

    def save(self, record: TaskRecord) -> None:
        self.records[record.task_id] = record

    def get(self, task_id: str) -> TaskRecord | None:
        return self.records.get(task_id)


@dataclass
class InMemoryTaskQueue:
    """离线测试使用的内存队列。"""

    items: list[str] = field(default_factory=list)

    def enqueue(self, task_id: str) -> None:
        self.items.append(task_id)

    def dequeue(self) -> str | None:
        return self.items.pop(0) if self.items else None


class RedisTaskQueue:
    """使用 ServBay Redis 的简单 FIFO 队列。"""

    def __init__(self, url: str, key: str = "langchain:lesson41:tasks") -> None:
        self.client = Redis.from_url(url, decode_responses=True)
        self.key = key

    def ping(self) -> bool:
        return bool(self.client.ping())

    def enqueue(self, task_id: str) -> None:
        self.client.rpush(self.key, task_id)

    def dequeue(self) -> str | None:
        value = self.client.lpop(self.key)
        return str(value) if value is not None else None


class PostgresTaskStore:
    """把任务状态保存到 ServBay PostgreSQL。"""

    def __init__(self, dsn: str, table_name: str = "langchain_lesson41_tasks") -> None:
        self.dsn = dsn
        self.table_name = table_name

    def ping(self) -> bool:
        with connect(self.dsn) as connection:
            connection.execute("SELECT 1")
        return True

    def ensure_schema(self) -> None:
        with connect(self.dsn) as connection:
            connection.execute(
                f"""
                CREATE TABLE IF NOT EXISTS {self.table_name} (
                    task_id TEXT PRIMARY KEY,
                    tenant_id TEXT NOT NULL,
                    question TEXT NOT NULL,
                    status TEXT NOT NULL,
                    result TEXT,
                    error TEXT
                )
                """
            )

    def save(self, record: TaskRecord) -> None:
        with connect(self.dsn) as connection:
            connection.execute(
                f"""
                INSERT INTO {self.table_name}
                    (task_id, tenant_id, question, status, result, error)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (task_id) DO UPDATE SET
                    tenant_id = EXCLUDED.tenant_id,
                    question = EXCLUDED.question,
                    status = EXCLUDED.status,
                    result = EXCLUDED.result,
                    error = EXCLUDED.error
                """,
                (
                    record.task_id,
                    record.tenant_id,
                    record.question,
                    record.status,
                    record.result,
                    record.error,
                ),
            )

    def get(self, task_id: str) -> TaskRecord | None:
        with connect(self.dsn) as connection:
            row = connection.execute(
                f"""
                SELECT task_id, tenant_id, question, status, result, error
                FROM {self.table_name}
                WHERE task_id = %s
                """,
                (task_id,),
            ).fetchone()
        if row is None:
            return None
        return TaskRecord(
            task_id=row[0],
            tenant_id=row[1],
            question=row[2],
            status=row[3],
            result=row[4],
            error=row[5],
        )


class TaskService:
    """提交任务、查询状态并处理一次任务。"""

    def __init__(self, store: TaskStore, queue: TaskQueue | None = None) -> None:
        self.store = store
        self.queue = queue or InMemoryTaskQueue()

    def submit(self, question: str, tenant_id: str = "demo") -> TaskRecord:
        record = TaskRecord(
            task_id=str(uuid4()),
            tenant_id=tenant_id,
            question=question,
        )
        self.store.save(record)
        self.queue.enqueue(record.task_id)
        return record

    def process_once(self, handler: Any) -> TaskRecord | None:
        task_id = self.queue.dequeue()
        if task_id is None:
            return None
        record = self.store.get(task_id)
        if record is None:
            return None
        record.status = "running"
        self.store.save(record)
        try:
            record.result = str(handler(record.question))
            record.status = "completed"
        except Exception as exc:  # noqa: BLE001 - 任务边界需要记录失败状态
            record.error = str(exc)
            record.status = "failed"
        self.store.save(record)
        return record


def _servbay_backends(
    settings: Settings,
) -> tuple[RedisTaskQueue | None, PostgresTaskStore | None]:
    """探测本机 ServBay；失败时返回 None，不影响离线课程运行。"""

    redis_queue = RedisTaskQueue(settings.redis_url)
    try:
        redis_queue.ping()
    except Exception:  # noqa: BLE001 - 探测失败时使用内存降级
        redis_queue = None

    postgres_store = PostgresTaskStore(settings.postgres_dsn)
    try:
        postgres_store.ping()
    except Exception:  # noqa: BLE001 - 探测失败时使用内存降级
        postgres_store = None
    return redis_queue, postgres_store


def run(model: Any, request: SyncChatRequest) -> None:
    """优先使用 ServBay，服务不可用时自动退回内存实现。"""

    del model
    print("\n=== 第 41 步：Redis 队列与 PostgreSQL 任务状态 ===")
    redis_queue, postgres_store = _servbay_backends(get_settings())
    queue: TaskQueue = redis_queue or InMemoryTaskQueue()
    store: TaskStore = postgres_store or InMemoryTaskStore()
    if postgres_store is not None:
        postgres_store.ensure_schema()
    print(f"Redis: {'已连接' if redis_queue else '不可用，使用内存队列'}")
    print(f"PostgreSQL: {'已连接' if postgres_store else '不可用，使用内存仓储'}")

    service = TaskService(store, queue)
    record = service.submit(request.question, tenant_id="demo-tenant")
    print(f"提交任务: {record.task_id} | 状态: {record.status}")
    finished = service.process_once(lambda question: f"已处理：{question}")
    print(f"处理结果: {finished.status if finished else '无任务'}")
