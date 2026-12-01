---
slug: /langchain/lesson-53-observability
title: "LangChain入门: 53 Agent 可观测性与结构化日志"
date: 2026-12-01
authors: peterlee
tags: [LangChain, Agent, 可观测性, 日志, 指标]
keywords: [LangChain入门, Agent可观测性, 结构化日志, trace_id, 指标, SLO]
description: "为 Agent 增加 trace_id、结构化日志和基础指标，学会定位慢请求、失败请求和任务积压。"
---

Agent 上线后，最常见的问题不是“能不能运行”，而是“为什么这次运行很慢或失败”。

第 53 步给 Agent 增加结构化日志、trace_id 和基础指标。

<!-- truncate -->

对应代码：[lesson_53_observability.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_53_observability.py)。

## 一、普通日志有什么问题

普通日志：

```text
调用模型失败了
```

它没有说明：

- 哪个用户触发；
- 哪个任务触发；
- 哪个租户触发；
- 调用了哪个工具；
- 花了多长时间；
- 是否可以重试。

结构化日志应该是 JSON：

```json
{
  "event": "agent.completed",
  "trace_id": "abc123",
  "latency_ms": 245,
  "answer_length": 120
}
```

这样日志系统可以按字段搜索和聚合。

## 二、trace_id 是什么

一次用户请求会经过多个模块：

```text
HTTP
  ↓
Agent
  ↓
Retriever
  ↓
Tool
  ↓
Model
```

trace_id 应该贯穿整个调用链。

出现错误时，只要搜索同一个 trace_id，就能还原完整过程。

## 三、记录开始、成功和失败

第 53 课的 run_observed 会记录：

```python
recorder.record(
    "agent.started",
    trace_id=trace_id,
    question_length=len(question),
)
```

成功时记录：

```python
recorder.record(
    "agent.completed",
    trace_id=trace_id,
    latency_ms=latency_ms,
    answer_length=len(answer),
)
```

失败时记录错误类型：

```python
recorder.record(
    "agent.failed",
    trace_id=trace_id,
    error_type=type(exc).__name__,
)
```

不要把 API Key、密码、完整 Prompt 和敏感用户内容直接写入日志。

## 四、指标和日志的区别

日志回答“这一次发生了什么”。

指标回答“整体趋势如何”。

常见指标：

- 请求总数；
- 成功数；
- 失败数；
- 平均延迟；
- P95 延迟；
- Token 用量；
- 工具调用次数；
- Redis 队列积压；
- PostgreSQL 查询耗时。

第 53 课使用 counters 做最小演示：

```python
{
    "agent.started": 1,
    "agent.completed": 1
}
```

生产环境可以把指标发送到 Prometheus、OpenTelemetry 或云监控系统。

## 五、如何定位慢请求

可以把一次调用拆成多个阶段：

```text
total_latency
  ├── prompt_latency
  ├── retrieval_latency
  ├── tool_latency
  └── model_latency
```

如果 total_latency 很高，需要知道是哪一段慢，而不是只看总耗时。

## 六、错误率和 SLO

例如定义：

```text
可用性目标：99.9%
成功率目标：99.5%
P95 延迟：小于 3 秒
```

然后按固定时间窗口统计。

没有指标，就无法判断系统是在变好还是变坏。

## 七、本步运行

```bash
uv run python main.py --step 53 --question "测试可观测性"
```

输出包含：

```text
指标: {'agent.started': 1, 'agent.completed': 1}
结构化日志: {"event": "agent.completed", ...}
```

## 八、本步小结

一个可维护的 Agent 至少需要：

- trace_id；
- 开始和结束事件；
- 失败事件；
- 延迟；
- 成功率；
- 队列积压；
- 敏感信息脱敏。

下一步会把长任务能力正式暴露成 Init/Step/Poll/Cancel API。

