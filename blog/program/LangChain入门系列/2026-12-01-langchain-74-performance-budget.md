---
slug: /langchain/lesson-74-performance-budget
title: "LangChain入门: 74 Agent性能、并发与成本基准"
date: 2026-12-01
authors: peterlee
tags: [LangChain, Agent, 性能, 并发, 成本]
keywords: [LangChain入门, Agent性能测试, asyncio并发, 延迟, 成本预算, 吞吐]
description: "学习用并发基准同时观察 Agent 的吞吐、延迟和估算成本，为后续优化提供可比较的数据。"
---

优化 Agent 不能只凭感觉。

需要回答：

- 10 个请求同时到达时能否完成？
- 平均耗时是多少？
- 每批请求大概花费多少？
- 并发提高后模型限流是否增加？

第 74 课实现一个最小性能基准。

<!-- truncate -->

对应代码：[lesson_74_performance_budget.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_74_performance_budget.py)。

## 一、定义性能报告

```python
@dataclass(frozen=True)
class PerformanceReport:
    total: int
    succeeded: int
    elapsed_ms: float
    estimated_cost: float
```

同时记录成功数、耗时和成本，避免只追求速度而忽略费用。

## 二、使用 asyncio 并发执行

```python
results = await asyncio.gather(
    *(handler(index) for index in range(total))
)
```

本课的 Handler 返回：

```python
return answer, cost
```

这样可以在基准结束后汇总估算费用。

## 三、运行示例

```bash
uv run python main.py --step 74 --question "测试 Agent 性能"
```

典型输出：

```text
并发结果: 20/20
耗时: 0.65ms | 估算成本: 0.02
优化方向: 缓存、批处理、并发上限、模型路由和 Token 预算
```

这个耗时只是本地教学 Handler 的耗时，不代表真实模型 API 的延迟。

## 四、生产压测要观察什么

真实模型压测至少需要记录：

- P50、P95、P99 延迟；
- 首 Token 时间；
- 完整响应时间；
- 错误率；
- 重试率；
- Token 数；
- Redis 和 PostgreSQL 连接数；
- 每个租户的并发数；
- 模型供应商限流响应。

不要把本地函数的毫秒级结果当成线上容量。

## 五、并发不等于无限并发

```asyncio.gather``` 只是同时发起任务。生产环境仍然需要：

- Semaphore 限制并发；
- 每个租户配额；
- 超时；
- 取消；
- 重试退避；
- Redis 队列；
- 成本预算。

第 55 课已经学习了 Semaphore 和超时，第 74 课把它们放到性能观测中。

## 六、优化顺序

通常可以按照这个顺序：

1. 先测量；
2. 找出最慢的 Span；
3. 对稳定结果增加缓存；
4. 减少无效上下文；
5. 选择合适模型；
6. 再调整并发；
7. 最后重新评测质量。

速度变快但答案质量下降，不算成功优化。

## 七、本步小结

性能优化必须同时看延迟、吞吐、错误和成本。第 74 课建立了最小基准，后续可以接真实模型和 Locust、k6 或云压测平台。

第 74 课代码位于 ```lessons/lesson_74_performance_budget.py```。

