---
slug: /langchain/lesson-51-inbox-outbox
title: "LangChain入门: 51 使用 Inbox/Outbox 保证事件可靠投递"
date: 2026-12-01
authors: peterlee
tags: [LangChain, PostgreSQL, Redis, Inbox, Outbox, 可靠性]
keywords: [LangChain入门, Inbox模式, Outbox模式, PostgreSQL事务, Redis Streams, 幂等消费, 可靠消息]
description: "把 PostgreSQL 事务、Redis Streams 和 Worker 连接起来，理解如何避免任务状态与事件消息不一致。"
---

第 50 步已经可以使用 Redis Streams 发布和消费事件。

但还有一个关键问题：任务写入成功了，事件发布失败怎么办？

第 51 步学习 Inbox/Outbox 模式，用 PostgreSQL 事务、Redis Streams 和幂等消费解决这个问题。

<!-- truncate -->

对应代码：[lesson_51_inbox_outbox.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_51_inbox_outbox.py)。

## 一、先看一个危险场景

假设用户提交了一个任务：

```text
1. 写入任务表
2. 发布 task.created 事件
```

如果这两个动作分开执行，就可能出现：

```text
任务表写入成功
服务在发布事件前崩溃
Redis 中没有 task.created
Worker 永远不知道这个任务
```

反过来也可能发生：

```text
事件发布成功
任务表写入失败
Worker 收到事件，却找不到任务
```

这就是“业务状态”和“消息状态”不一致。

## 二、Outbox 模式

Outbox 的核心思路是：

```text
业务表 + Outbox 表
        ↓
同一个数据库事务
        ↓
事务成功后再由 Relay 发布事件
```

用户提交任务时，不直接发送 Redis 事件，而是在同一个 PostgreSQL 事务中写入：

1. 任务表；
2. Outbox 表。

只要事务提交成功，任务和待发送事件就一定同时存在。

## 三、Outbox 表是什么

第 51 课使用这样的 Outbox 结构：

```text
event_id
task_id
event_type
payload
status
created_at
published_at
```

status 有两个核心状态：

- pending：等待 Relay 发布；
- published：已经成功发送。

Outbox 事件示例：

```json
{
  "event_id": "task.created:task-001",
  "task_id": "task-001",
  "event_type": "task.created",
  "payload": {
    "question": "生成周报"
  },
  "status": "pending"
}
```

## 四、在同一个事务中写入

核心代码：

```python
with connect(self.dsn) as connection:
    inserted = connection.execute(
        """
        INSERT INTO tasks (task_id, question)
        VALUES (%s, %s)
        ON CONFLICT (task_id) DO NOTHING
        RETURNING task_id
        """,
        (task_id, question),
    ).fetchone()

    if inserted is None:
        return False

    connection.execute(
        """
        INSERT INTO outbox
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
```

with 代码块结束时，psycopg 会提交事务。

如果中途抛出异常，任务和 Outbox 事件都会回滚。

## 五、为什么需要唯一约束

任务提交可能因为网络超时被客户端重复发送。

如果没有唯一约束：

```text
第一次请求 → task-001
第二次重试 → 又创建 task-001
```

第 51 课给 tasks.task_id 和 outbox.event_id 设置了主键。

再次提交相同 task_id 时：

```python
ON CONFLICT (task_id) DO NOTHING
```

数据库会拒绝重复写入，方法返回 False。

这就是数据库层面的幂等保护。

## 六、Outbox Relay 是什么

Relay 是一个后台 Worker，负责把 pending 事件转发到 Redis Streams：

```text
查询 pending Outbox
       ↓
发布到 Redis Streams
       ↓
发布成功
       ↓
更新 Outbox 为 published
```

伪代码：

```python
event = repository.pending_outbox()[0]

redis_bus.publish(
    event.event_type,
    event.task_id,
    event.payload,
)

repository.mark_published(event.event_id)
```

顺序不能反过来。

如果先把 Outbox 标记为 published，再发布 Redis，服务崩溃后就会出现“数据库认为已经发布，但 Redis 实际没有消息”。

## 七、发布失败怎么办

如果 Redis 暂时不可用：

```text
Outbox 仍然是 pending
       ↓
下一轮 Relay 继续读取
       ↓
Redis 恢复
       ↓
事件重新发布
       ↓
成功后标记 published
```

第 51 课的 relay_once 只有在 publisher 成功返回后才更新状态。

这是一种非常重要的可靠性原则：

> 先完成外部动作，再记录动作成功。

但它也带来一个现实问题：如果 Redis 已经收到消息，数据库还没有来得及标记 published，Relay 重启后可能再次发送同一个事件。

所以消费者必须幂等。

## 八、Inbox 模式

Inbox 用来记录消费者已经处理过哪些事件。

```text
event_id
consumer
status
updated_at
```

主键是：

```text
(event_id, consumer)
```

这意味着同一个消费者不能重复处理同一个事件。

消费流程：

```text
收到 Redis 事件
       ↓
写入 Inbox = processing
       ↓
执行业务处理
       ↓
成功：completed
失败：failed
```

如果同一个事件再次到达：

```python
if status == "completed":
    return False
```

Worker 会跳过它。

## 九、Inbox 为什么不能只靠 Redis 去重

Redis Streams 的消息 ID 可以帮助定位消息，但业务去重最好放在 PostgreSQL。

原因是：

- Redis 可能过期或清理数据；
- 不同事件系统的 ID 规则不同；
- 业务数据和消费记录需要一起查询；
- 审计时需要知道哪个消费者处理过哪个事件。

Inbox 表是业务侧的处理记录。

Redis 负责传输，PostgreSQL 负责长期记录。

## 十、完整链路

第 51 课把前面几课组合成这样：

```text
用户请求
   ↓
PostgreSQL 事务
   ├── tasks
   └── outbox(status=pending)
             ↓
       Outbox Relay
             ↓
       Redis Streams
             ↓
          Worker
             ↓
       inbox(processing)
             ↓
       LangGraph / Agent
             ↓
       inbox(completed)
```

每一层都有单独职责：

- tasks：业务状态；
- outbox：待发送事件；
- Redis Streams：异步传输；
- inbox：消费去重；
- LangGraph：Agent 流程执行。

## 十一、实际运行

项目仍然使用 ServBay 的本机 PostgreSQL 和 Redis。

运行：

```bash
uv run python main.py --step 51 --question "生成一份 Inbox Outbox 学习任务"
```

输出类似：

```text
=== 第 51 步：PostgreSQL Inbox/Outbox 模式 ===
Inbox 处理任务: ...
事件后端: ServBay PostgreSQL + Redis Streams
任务写入成功: 是
事件消费成功: 是
```

数据库中可以查看：

```sql
SELECT status, count(*)
FROM langchain_lesson51_outbox
GROUP BY status;

SELECT status, count(*)
FROM langchain_lesson51_inbox
GROUP BY status;
```

成功运行后，Outbox 应该出现 published，Inbox 应该出现 completed。

## 十二、和第 50 课的区别

第 50 课关注 Redis Streams 本身：

- 如何发布；
- 如何消费；
- 如何创建 Consumer Group；
- 如何 ACK。

第 51 课关注业务可靠性：

- 任务和事件如何保持一致；
- 发布失败如何重试；
- 重复事件如何去重；
- 消费状态如何审计。

两课合起来，才是比较完整的事件驱动 Agent 基础。

## 十三、生产环境还要补充什么

本课是学习版，生产环境还需要：

1. Relay 使用多个 Worker；
2. 查询 pending 事件时使用锁和跳过锁；
3. 记录 retry_count 和 last_error；
4. 超过重试次数后进入死信表或死信 Stream；
5. 为 processing 状态增加租约和超时；
6. 让外部工具调用使用幂等键；
7. 监控 Outbox 积压和 Inbox 失败数；
8. 定期清理已经完成的历史事件。

尤其要注意：

Inbox/Outbox 不能让外部副作用自动变成 exactly-once。

例如发送邮件、扣款、调用第三方 API，仍然需要业务幂等设计。

## 十四、本步小结

本课记住三个关键词：

```text
Outbox：可靠保存待发送事件
Relay：把事件转发到消息系统
Inbox：记录并去重消费结果
```

第 50 课解决了“事件如何消费”。

第 51 课解决了“业务状态和事件如何保持一致”。

下一步可以继续学习事件失败重试、Pending Entries List 和死信队列。

## 十五、练习题

1. 让 Redis 暂时不可用，观察 Outbox 是否仍保持 pending；
2. 手动重复执行 Relay，确认 Inbox 不会重复处理；
3. 给 Outbox 增加 retry_count 和 last_error；
4. 为 processing 状态增加超时恢复；
5. 把第 49 课的 LangGraph Durable Execution 放进 Worker。

