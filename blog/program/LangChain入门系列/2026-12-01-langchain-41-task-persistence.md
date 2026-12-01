---
slug: /langchain/lesson-41-task-persistence
title: "LangChain入门: 41 设计可持久化的长任务队列"
date: 2026-12-01
authors: peterlee
tags: [LangChain, Agent, 任务队列, Redis, PostgreSQL, 生产实践]
keywords: [LangChain入门, 任务队列, Redis, PostgreSQL, TaskStore, Worker, 长任务]
description: "从任务状态、仓储接口和 Worker 入手，理解如何把 Agent 长任务从 HTTP 请求中拆出来。"
---

前面的 Agent 大多在一次命令或一次 HTTP 请求中完成。

真实业务中，报告生成、批量检索和外部审批可能要运行很久。

第 41 步把长任务拆成三部分：

- TaskStore 保存任务状态；
- Queue 保存待处理任务；
- Worker 负责执行任务。

<!-- truncate -->

对应代码：[lesson_41_task_persistence.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_41_task_persistence.py)。

## 一、为什么不能让 HTTP 请求一直等待

如果一个请求需要 10 分钟，就会遇到连接超时、进程重启丢失、并发连接占满和无法查看进度等问题。

更合理的流程是：

```text
POST /tasks
  ↓
立即返回 task_id
  ↓
Worker 后台执行
  ↓
GET /tasks/{task_id} 查询状态
```

## 二、任务状态

最小任务记录：

```python
@dataclass
class TaskRecord:
    task_id: str
    tenant_id: str
    question: str
    status: str = "queued"
    result: str | None = None
    error: str | None = None
```

状态至少要区分 queued、running、completed 和 failed。

## 三、仓储接口

```python
class TaskStore(Protocol):
    def save(self, record: TaskRecord) -> None: ...
    def get(self, task_id: str) -> TaskRecord | None: ...
```

代码里同时保留了 InMemoryTaskStore，方便单元测试完全离线运行。

本机学习环境使用 ServBay 提供的 Redis 和 PostgreSQL：

- Redis：保存待处理任务 ID，适合队列和快速读取；
- PostgreSQL：保存任务记录，适合查询、审计和长期保存；
- Redis + PostgreSQL：队列与业务状态各司其职。

配置放在项目根目录的 .env 中，代码只读取配置，不把密码写死：

```ini
REDIS_URL=redis://:你的Redis密码@127.0.0.1:6379/0
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5432
POSTGRES_USER=你的PostgreSQL用户
POSTGRES_PASSWORD=你的PostgreSQL密码
POSTGRES_DB=postgres
```

对应的两个适配器分别是 RedisTaskQueue 和 PostgresTaskStore：

```python
queue = RedisTaskQueue(settings.redis_url)
store = PostgresTaskStore(settings.postgres_dsn)
store.ensure_schema()
service = TaskService(store, queue)
```

业务服务仍然只依赖 TaskQueue 和 TaskStore 协议，所以将来换成云 Redis 或云 PostgreSQL 时，不需要改任务流程。

业务服务不应该依赖某个具体数据库类，而应该依赖 TaskStore 接口。

## 四、Worker 如何处理任务

```python
def process_once(self, handler):
    task_id = self.queue.dequeue()
    record = self.store.get(task_id)
    record.status = "running"
    self.store.save(record)

    try:
        record.result = handler(record.question)
        record.status = "completed"
    except Exception as exc:
        record.error = str(exc)
        record.status = "failed"

    self.store.save(record)
```

运行 `uv run python main.py --step 41` 会先探测本机 ServBay：

```text
Redis: 已连接
PostgreSQL: 已连接
提交任务: ... | 状态: queued
处理结果: completed
```

如果某个服务暂时没有启动，课程会自动退回内存实现，这样你仍能学习流程；生产环境还需要补充重试次数、锁或租约、心跳、超时、死信队列和优雅关闭。

## 五、本步小结

```text
请求负责创建任务
队列负责传递任务
Worker 负责执行任务
数据库负责保存状态
前端负责查询进度
```

这样 Agent 才能在进程重启、网络断开和多实例部署后继续运行。

