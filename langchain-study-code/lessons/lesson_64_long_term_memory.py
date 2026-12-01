"""第 64 步：使用 PostgreSQL 保存跨会话长期记忆。"""

from dataclasses import dataclass, field
from typing import Any, Protocol

from psycopg import connect

from schemas import SyncChatRequest
from settings import get_settings


@dataclass(frozen=True)
class MemoryRecord:
    tenant_id: str
    user_id: str
    memory_key: str
    content: str


class LongTermMemoryStore(Protocol):
    def put(self, record: MemoryRecord) -> None: ...

    def get(self, tenant_id: str, user_id: str, memory_key: str) -> MemoryRecord | None: ...


@dataclass
class InMemoryLongTermMemoryStore:
    records: dict[tuple[str, str, str], MemoryRecord] = field(default_factory=dict)

    def put(self, record: MemoryRecord) -> None:
        self.records[(record.tenant_id, record.user_id, record.memory_key)] = record

    def get(self, tenant_id: str, user_id: str, memory_key: str) -> MemoryRecord | None:
        return self.records.get((tenant_id, user_id, memory_key))


class PostgresLongTermMemoryStore:
    """用租户、用户和 key 组成唯一边界，避免跨租户读取记忆。"""

    table_name = "langchain_lesson64_memories"

    def __init__(self, dsn: str) -> None:
        self.dsn = dsn

    def ping(self) -> bool:
        with connect(self.dsn) as connection:
            connection.execute("SELECT 1")
        return True

    def ensure_schema(self) -> None:
        with connect(self.dsn) as connection:
            connection.execute(
                f"""
                CREATE TABLE IF NOT EXISTS {self.table_name} (
                    tenant_id TEXT NOT NULL,
                    user_id TEXT NOT NULL,
                    memory_key TEXT NOT NULL,
                    content TEXT NOT NULL,
                    PRIMARY KEY (tenant_id, user_id, memory_key)
                )
                """
            )

    def put(self, record: MemoryRecord) -> None:
        with connect(self.dsn) as connection:
            connection.execute(
                f"""
                INSERT INTO {self.table_name} (tenant_id, user_id, memory_key, content)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (tenant_id, user_id, memory_key)
                DO UPDATE SET content = EXCLUDED.content
                """,
                (record.tenant_id, record.user_id, record.memory_key, record.content),
            )

    def get(self, tenant_id: str, user_id: str, memory_key: str) -> MemoryRecord | None:
        with connect(self.dsn) as connection:
            row = connection.execute(
                f"""
                SELECT tenant_id, user_id, memory_key, content
                FROM {self.table_name}
                WHERE tenant_id = %s AND user_id = %s AND memory_key = %s
                """,
                (tenant_id, user_id, memory_key),
            ).fetchone()
        if row is None:
            return None
        return MemoryRecord(*row)


def run(model: Any, request: SyncChatRequest) -> None:
    del model
    print("\n=== 第 64 步：PostgreSQL 跨会话长期记忆 ===")
    record = MemoryRecord("demo-tenant", "demo-user", "learning-goal", request.question)
    store: LongTermMemoryStore = InMemoryLongTermMemoryStore()
    backend = "InMemoryLongTermMemoryStore"
    try:
        postgres = PostgresLongTermMemoryStore(get_settings().postgres_dsn)
        postgres.ping()
        postgres.ensure_schema()
        store = postgres
        backend = "ServBay PostgreSQL"
    except Exception as exc:  # noqa: BLE001 - 教学环境保留离线降级路径
        print(f"PostgreSQL 不可用，原因类型: {type(exc).__name__}")
    store.put(record)
    restored = store.get(record.tenant_id, record.user_id, record.memory_key)
    print(f"长期记忆后端: {backend}")
    print(f"跨会话恢复: {restored.content if restored else '未找到'}")
