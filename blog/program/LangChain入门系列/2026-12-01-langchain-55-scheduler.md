---
slug: /langchain/lesson-55-scheduler
title: "LangChain入门: 55 任务优先级、并发和超时控制"
date: 2026-12-01
authors: peterlee
tags: [LangChain, Agent, 并发, 调度, 超时]
keywords: [LangChain入门, Agent调度, 优先级队列, asyncio并发, Semaphore, wait_for]
description: "学习如何给 Agent 任务设置优先级、并发上限和超时，避免慢任务拖垮整个 Worker。"
---

当任务数量增加后，Worker 不能无限并发执行。

第 55 步学习优先级、Semaphore 并发限制和 wait_for 超时。

<!-- truncate -->

对应代码：[lesson_55_scheduler.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_55_scheduler.py)。

## 一、为什么需要调度

如果同时执行 100 个模型任务，可能导致：

- API 被限流；
- 内存快速增长；
- 数据库连接耗尽；
- 单个慢任务拖住整体；
- 成本瞬间失控。

调度器需要控制同时运行的任务数量。

## 二、优先级

第 55 课的 Job：

```python
@dataclass(frozen=True)
class Job:
    job_id: str
    priority: int
    timeout_seconds: float = 1.0
```

priority 越大越优先：

```python
ordered = sorted(
    jobs,
    key=lambda item: item.priority,
    reverse=True,
)
```

## 三、并发上限

使用 asyncio.Semaphore：

```python
semaphore = asyncio.Semaphore(concurrency)

async with semaphore:
    value = await handler(job)
```

即使一次提交很多任务，也只有 concurrency 个任务同时进入 Handler。

## 四、超时控制

```python
value = await asyncio.wait_for(
    handler(job),
    job.timeout_seconds,
)
```

超时后返回 timeout，而不是让整个批次永久等待。

每个任务都应该有自己的超时，不能只依赖 HTTP 请求超时。

## 五、失败隔离

一个任务失败，不应该取消整个批次：

```python
try:
    value = await handler(job)
except TimeoutError:
    return JobResult(job.job_id, "timeout")
except Exception:
    return JobResult(job.job_id, "failed")
```

这样可以得到每个任务自己的结果。

## 六、运行示例

```bash
uv run python main.py --step 55 --question "批量生成摘要"
```

输出：

```text
执行顺序: ['urgent', 'normal']
结果: ['completed', 'completed']
```

## 七、生产环境注意事项

调度器还需要结合：

- Redis Streams 消费组；
- 任务优先级字段；
- 租约和心跳；
- 取消信号；
- 重试和死信队列；
- Token 预算；
- 每个租户的配额。

不要只在 Python 进程内保存关键调度状态，进程重启后应能从 PostgreSQL 或 Redis 恢复。

## 八、本步小结

本课的三个关键工具：

```text
sorted        控制优先级
Semaphore     控制并发
wait_for      控制超时
```

下一阶段会把这些能力用于多 Agent 协作、动态规划和 MCP 工具治理。

