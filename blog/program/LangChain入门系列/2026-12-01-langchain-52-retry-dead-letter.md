---
slug: /langchain/lesson-52-retry-dead-letter
title: "LangChain入门: 52 事件失败重试与死信队列"
date: 2026-12-01
authors: peterlee
tags: [LangChain, Redis, Agent, 重试, 死信队列]
keywords: [LangChain入门, Redis Streams重试, Pending消息, 死信队列, retry, DLQ]
description: "学习 Agent 任务失败后的重试、最大尝试次数和死信队列，避免临时故障直接丢失任务。"
---

第 51 步解决了事件可靠投递，但 Worker 处理事件时仍然可能失败。

第 52 步学习失败重试、最大尝试次数和死信队列。

<!-- truncate -->

对应代码：[lesson_52_retry_dead_letter.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_52_retry_dead_letter.py)。

## 一、为什么需要重试

网络超时、模型服务暂时不可用、第三方接口限流，都可能只是临时故障。

如果失败一次就永久丢弃任务，系统的可靠性会很差。

常见流程：

```text
第一次失败
  ↓
等待后重试
  ↓
第二次失败
  ↓
继续重试
  ↓
超过最大次数
  ↓
进入死信队列
```

## 二、什么错误可以重试

适合重试：

- 网络超时；
- HTTP 429；
- 临时 5xx；
- Redis 或数据库短暂断开；
- 第三方服务临时不可用。

不适合盲目重试：

- 参数校验失败；
- 权限不足；
- Prompt 明确不合法；
- 业务对象不存在；
- 重复扣款等不可幂等操作。

重试策略必须根据错误类型判断。

## 三、最大重试次数

第 52 课使用 max_attempts 限制次数：

```python
worker = InMemoryRetryWorker(max_attempts=3)
```

每次处理前增加 attempts：

```python
message.attempts += 1
```

如果处理失败且次数还没达到上限，就放回 pending。

如果达到上限，就进入 dead_letters。

## 四、死信队列是什么

死信队列保存已经多次失败、需要人工处理的消息。

```text
正常事件流
  ↓
Worker
  ├── 成功 → ACK
  ├── 临时失败 → 重试
  └── 多次失败 → Dead Letter Stream
```

死信消息不能静默丢弃，至少要保留：

- 原始消息 ID；
- 任务 ID；
- 最后错误；
- 重试次数；
- 第一次失败时间；
- 最后失败时间。

## 五、和 Redis Streams 的关系

Redis Streams 消费失败时，如果没有 XACK，消息会留在 Pending Entries List。

生产 Worker 通常会：

1. 使用 XPENDING 查询积压；
2. 使用 XAUTOCLAIM 认领超时消息；
3. 增加 retry_count；
4. 超过上限后写入死信 Stream；
5. 对原消息执行 XACK。

第 52 课先用内存 Worker 演示业务规则，并用 ServBay Redis 保存死信 Stream。

## 六、退避时间

不能失败后立即无限重试，否则会把故障服务压得更严重。

常见退避：

```python
delay = min(base * 2 ** attempts, max_delay)
```

例如：

```text
第 1 次：1 秒
第 2 次：2 秒
第 3 次：4 秒
第 4 次：8 秒
```

生产环境还可以加入随机抖动，避免多个 Worker 同时重试。

## 七、本步运行

```bash
uv run python main.py --step 52 --question "测试失败重试"
```

输出：

```text
重试轨迹: ['retry', 'retry', 'completed']
死信后端: ServBay Redis Stream
最终状态: completed
```

如果故意让 Handler 永远失败，最终状态应该是 dead-letter。

## 八、本步小结

重试不是越多越好。

需要同时考虑：

- 错误是否临时；
- 操作是否幂等；
- 最大重试次数；
- 退避策略；
- 死信处理流程；
- 监控和人工介入。

下一步将学习如何把这些 Worker 行为记录成结构化日志和指标。

