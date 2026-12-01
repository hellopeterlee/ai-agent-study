---
slug: /langchain/lesson-50-redis-streams
title: "LangChain入门: 50 使用 Redis Streams 构建事件驱动 Agent"
date: 2026-12-01
authors: peterlee
tags: [LangChain, Redis, Redis Streams, Agent, 事件驱动]
keywords: [LangChain入门, Redis Streams, XADD, XREADGROUP, XACK, Consumer Group, 事件驱动]
description: "从任务队列升级到事件流，学习 Redis Streams 的发布、消费组、ACK 和 Worker 处理模型。"
---

第 41 步使用 Redis List 保存待处理任务。

List 适合简单的先进先出队列，但当我们需要多个 Worker、消费确认、失败重试和消费进度时，Redis Streams 更合适。

第 50 步使用 ServBay Redis 构建一个最小事件驱动 Agent 系统。

<!-- truncate -->

对应代码：[lesson_50_redis_streams.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_50_redis_streams.py)。

## 一、为什么需要事件驱动

同步调用通常是这样：

```text
HTTP 请求
  ↓
调用 Agent
  ↓
等待模型和工具执行
  ↓
返回响应
```

如果 Agent 任务很慢，请求连接就会一直占用。

事件驱动的方式是：

```text
HTTP 请求
  ↓
发布 task.created 事件
  ↓
立即返回
  ↓
Worker 异步消费事件
  ↓
更新任务状态
```

Producer 只负责发布事件，Consumer 只负责处理事件。

两者通过 Redis Streams 解耦。

## 二、Redis List 和 Redis Streams 的区别

第 41 步使用 Redis List：

```python
redis.rpush("tasks", task_id)
task_id = redis.lpop("tasks")
```

它很简单，但有几个限制：

- 消费者没有明确的消费组；
- 取出后如果 Worker 崩溃，任务可能丢失；
- 不方便查看消费进度；
- 多个 Worker 的处理记录不够清晰。

Redis Streams 更像一个追加写入的事件日志：

```text
stream
  ├── 1710000000000-0 task.created
  ├── 1710000000001-0 task.started
  └── 1710000000002-0 task.completed
```

每条消息都有自己的事件 ID，消费者可以通过消费组协作处理。

## 三、发布事件：XADD

Redis Streams 使用 XADD 写入消息：

```python
event_id = redis.xadd(
    "langchain:lesson50:events",
    {
        "event_type": "task.created",
        "task_id": "task-001",
        "payload": json.dumps({
            "question": "生成周报"
        }),
    },
)
```

Redis 会自动生成类似这样的事件 ID：

```text
1740000000000-0
```

前面的数字表示时间戳，后面的数字用于区分同一毫秒内的多条消息。

事件通常包含三部分：

- event_type：事件类型；
- task_id：业务任务编号；
- payload：事件携带的数据。

事件类型应该使用业务名，例如：

```text
task.created
task.started
task.completed
task.failed
human.approval.required
```

## 四、Consumer Group 是什么

Consumer Group 可以理解为一个 Worker 团队。

```text
Redis Stream
      ↓
agent-workers 消费组
    ↙       ↘
worker-1  worker-2
```

同一个消费组中的一条消息只会交给其中一个 Worker。

如果有 100 条任务和 4 个 Worker，Redis 会把任务分配给这些 Worker，而不是让每个 Worker 都重复处理 100 条消息。

创建消费组：

```python
redis.xgroup_create(
    name="langchain:lesson50:events",
    groupname="agent-workers",
    id="0",
    mkstream=True,
)
```

mkstream=True 表示 Stream 不存在时自动创建。

重复创建同一个消费组会得到 BUSYGROUP 错误，所以代码需要把 BUSYGROUP 当作“已经存在”处理，其他错误仍然应该抛出。

## 五、消费事件：XREADGROUP

Worker 使用 XREADGROUP 获取消息：

```python
messages = redis.xreadgroup(
    groupname="agent-workers",
    consumername="worker-1",
    streams={
        "langchain:lesson50:events": ">"
    },
    count=1,
    block=1000,
)
```

这里有三个关键参数：

- groupname：消费者属于哪个消费组；
- consumername：当前 Worker 的名字；
- 大于号：只读取还没有分配给这个消费组的新消息；
- block：没有消息时最多等待多少毫秒。

block=1000 表示最多等待 1 秒，避免 Worker 不断空转消耗 CPU。

## 六、为什么必须 ACK

Worker 收到消息后，不能马上确认。

正确顺序是：

```text
读取消息
  ↓
执行业务逻辑
  ↓
业务处理成功
  ↓
XACK 确认
```

代码：

```python
event = decode_message(message)

handle_event(event)

redis.xack(
    "langchain:lesson50:events",
    "agent-workers",
    message_id,
)
```

如果 Worker 在 handle_event 期间崩溃，消息没有被 ACK，Redis 会把它保留在 Pending Entries List 中。

这就给了我们重试和故障恢复的机会。

## 七、失败消息如何处理

本课为了保持简单，演示的是“成功后 ACK”。

生产环境还需要处理 Pending 消息：

```text
Worker 崩溃
  ↓
消息没有 ACK
  ↓
进入 Pending Entries List
  ↓
其他 Worker 检查超时消息
  ↓
重新认领并重试
```

常见策略：

1. 记录消息的重试次数；
2. 超过最大次数后写入死信 Stream；
3. 对外部副作用使用幂等键；
4. 处理失败时保留错误原因；
5. 通过 XPENDING 检查积压和超时消息。

Redis Streams 解决的是消息可靠传递，不会自动保证业务逻辑幂等。

## 八、事件总线的代码结构

第 50 课定义了一个 StreamEvent：

```python
@dataclass(frozen=True)
class StreamEvent:
    event_id: str
    event_type: str
    task_id: str
    payload: dict[str, Any]
```

再定义 EventBus 协议：

```python
class EventBus(Protocol):
    def publish(
        self,
        event_type: str,
        task_id: str,
        payload: dict[str, Any],
    ) -> str:
        ...

    def consume_once(
        self,
        handler: EventHandler,
    ) -> StreamEvent | None:
        ...
```

这样业务流程依赖 EventBus，而不是直接依赖 Redis。

测试时可以注入 InMemoryEventBus，真实环境再注入 RedisEventBus。

## 九、运行示例

项目使用 ServBay Redis，配置仍然放在 .env：

```ini
REDIS_URL=redis://:你的Redis密码@127.0.0.1:6379/0
```

运行：

```bash
uv run python main.py --step 50 --question "生成一份 Redis Streams 学习任务"
```

输出类似：

```text
=== 第 50 步：Redis Streams 事件驱动 ===
Worker 收到事件: task.created
事件后端: ServBay Redis Streams
消费并确认: 成功
```

Producer 发布了一条任务创建事件，Worker 消费事件，处理成功后执行 ACK。

## 十、和 LangGraph 如何结合

Redis Streams 负责“把事件送到 Worker”。

LangGraph 负责“Worker 内部如何执行 Agent 流程”。

完整结构可以是：

```text
Redis Streams
  ↓
Worker
  ↓
LangGraph
  ├── 检索节点
  ├── 工具调用节点
  ├── 人工确认节点
  └── 结果整理节点
  ↓
PostgreSQL 保存业务状态
```

这几层职责不同：

- Redis Streams：消息传递；
- LangGraph：流程编排；
- PostgreSQL：长期状态和查询；
- LangChain：模型、Prompt、Retriever 和工具抽象。

## 十一、常见错误

### 1. 每个 Worker 使用相同 consumer name

同一个消费组中，每个 Worker 应该有不同的 consumer name，否则故障定位和 Pending 管理会变得困难。

### 2. 业务成功前就 ACK

如果先 ACK，再执行模型或工具调用，Worker 崩溃后消息不会重试，任务可能丢失。

### 3. 把大对象全部放进 Stream

事件只应该携带必要字段。大文档、完整对话和模型输出应该放在数据库或对象存储中，事件里只保存 ID。

### 4. 没有限制 Stream 长度

长期运行的 Stream 会无限增长。可以使用 MAXLEN 或定期归档，避免 Redis 内存持续增长。

## 十二、本步小结

本课记住四个 Redis Streams 命令：

```text
XADD       发布事件
XGROUP     创建消费组
XREADGROUP 消费事件
XACK       确认处理成功
```

第 41 步解决了“把任务放进队列”。

第 50 步进一步解决了“多个 Worker 如何可靠地消费事件”。

下一步可以学习如何使用 Redis Streams 的 Pending Entries List、消息重试和死信队列，构建更可靠的 Worker。

## 十三、练习题

1. 让两个 Worker 共享同一个消费组，观察消息如何分配；
2. 在 handler 中故意抛出异常，观察消息没有 ACK 的状态；
3. 使用 XPENDING 查看 Pending 消息；
4. 增加 retry_count，超过 3 次后写入 task.dead-letter Stream；
5. 把第 41 步的任务状态更新和第 50 步的事件消费连接起来。

