---
slug: /langchain/lesson-68-double-texting
title: "LangChain入门: 68 Double Texting与并发会话治理"
date: 2026-12-01
authors: peterlee
tags: [LangChain, LangGraph, 并发, 会话, Agent Server]
keywords: [LangChain入门, Double Texting, 会话并发, enqueue, reject, interrupt, rollback]
description: "学习同一个会话同时收到多次请求时如何排队、拒绝、中断或回滚，避免 Agent 状态互相覆盖。"
---

用户可能在 Agent 还没有回答完时再次发送消息。这种情况叫 Double Texting。

如果不处理，两个运行可能同时修改同一个线程状态，导致答案混乱。

<!-- truncate -->

对应代码：[lesson_68_double_texting.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_68_double_texting.py)。

## 一、四种处理策略

第 68 课实现四种常见策略：

- enqueue：当前运行结束后排队执行；
- reject：直接拒绝新的请求；
- interrupt：停止当前运行，处理新请求；
- rollback：回滚当前运行，再处理新请求。

简单理解：

```text
同一个 thread_id + 新请求
  -> 排队 / 拒绝 / 中断 / 回滚
```

## 二、用 thread_id 找到冲突

协调器用 ```thread_id``` 保存当前运行：

```python
@dataclass
class RunCoordinator:
    active: dict[str, RunRecord] = field(default_factory=dict)
    queued: list[RunRecord] = field(default_factory=list)
```

提交请求时先检查该会话是否已经有运行中的任务。

## 三、enqueue 示例

```python
first = coordinator.submit(
    "conversation-1",
    "enqueue",
    "run-1",
)
second = coordinator.submit(
    "conversation-1",
    "enqueue",
    "run-2",
)
```

第二次提交会进入队列。第一个完成后，协调器提升第二个运行：

```python
coordinator.finish("conversation-1")
```

输出：

```text
第一次运行: run-1 | 第二次提交: queued
排队后当前运行: run-2
```

## 四、如何选择策略

聊天助手通常适合 ```enqueue```，保证用户消息按顺序处理。

实时控制类 Agent 可能适合 ```interrupt```，新指令到达后停止旧任务。

高成本任务可以使用 ```reject```，避免重复消耗模型费用。

如果新请求代表“重新开始”，可以使用 ```rollback```，但必须明确告诉用户旧运行的结果不会保留。

## 五、生产环境需要持久化

本课使用内存协调器是为了理解状态转换。生产环境需要把运行状态保存到 Redis 或 PostgreSQL，并考虑：

- Worker 重启后的恢复；
- 取消信号；
- 运行超时；
- 同一 thread 的分布式锁；
- 用户权限；
- 审计日志。

不能只依赖单个 Python 进程的字典。

## 六、本步小结

Double Texting 的重点不是某个 API，而是明确同一会话的并发语义。只要先选定 enqueue、reject、interrupt 或 rollback，后续的状态和测试就会清晰很多。

第 68 课代码位于 ```lessons/lesson_68_double_texting.py```。

