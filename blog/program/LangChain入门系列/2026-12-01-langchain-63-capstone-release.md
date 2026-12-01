---
slug: /langchain/lesson-63-capstone-release
title: "LangChain入门: 63 综合项目、Smoke Test 与最终发布"
date: 2026-12-01
authors: peterlee
tags: [LangChain, Agent, 发布, 测试, 压测]
keywords: [LangChain入门, Agent综合项目, Smoke Test, 并发压测, 发布审查]
description: "把缓存、发布门禁和企业知识库 Agent 串成一次综合发布检查，完成 LangChain 入门项目收尾。"
---

前面的课程分别学习了缓存、预算、发布门禁和企业知识库 Agent。真正发布时，需要把这些能力组合起来验证。

第 63 课是当前入门项目的综合收尾：

- Smoke Test 检查关键功能；
- 并发测试检查基础吞吐；
- 发布前输出统一报告。

<!-- truncate -->

对应代码：[lesson_63_capstone_release.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_63_capstone_release.py)。

## 一、Smoke Test 是什么

Smoke Test 不是完整测试，而是用极少的请求确认系统“没有冒烟”。

本课检查两个关键能力：

```python
def run_smoke_suite(root: Path) -> list[SmokeResult]:
    release = validate_release(root)
    knowledge = EnterpriseKnowledgeAgent().answer(
        "smoke-tenant",
        "什么是 LangGraph",
    )

    return [
        SmokeResult(
            "release-gate",
            release.ready,
            "发布文件和安全边界",
        ),
        SmokeResult(
            "knowledge-agent",
            knowledge.grounded,
            "回答包含引用",
        ),
    ]
```

如果发布清单不完整，或者知识库回答没有引用，Smoke Test 就应该失败。

## 二、为什么还要做并发测试

单次请求成功，不能证明多个请求同时到来时也没问题。

本课使用 ```asyncio.gather``` 并发执行多个 Handler：

```python
async def run_load_test(total, handler):
    started = time.perf_counter()
    results = await asyncio.gather(
        *(handler(index) for index in range(total))
    )
    elapsed_ms = (time.perf_counter() - started) * 1000
    return LoadReport(
        total=total,
        succeeded=len(results),
        elapsed_ms=round(elapsed_ms, 2),
    )
```

这只是最小的教学压测，不代表生产容量。生产压测还要观察：

- P50、P95、P99 延迟；
- 错误率；
- Redis 和 PostgreSQL 连接数；
- 模型限流；
- CPU、内存；
- 每个租户的并发量。

## 三、把缓存也纳入发布检查

综合入口先执行一次缓存调用：

```python
cache = InMemoryResponseCache()
run_with_cache(
    request.question,
    cache,
    Budget(1_000, 0.10),
    lambda question: (question, 10, 0.001),
)
```

在完整系统中，可以把这里替换成 ServBay Redis，并追加第二次请求验证命中；还可以把预算超限、Redis 不可用、知识库为空都加入失败用例。

## 四、运行综合课程

```bash
uv run python main.py --step 63 --question "检查本次 Agent 发布"
```

典型输出：

```text
Smoke Test: 2/2
并发压测: 10/10 | 0.29ms
综合项目状态: 可以进入发布审查
```

```2/2``` 表示两个 Smoke Test 都通过；```10/10``` 表示十个并发任务都得到结果。

## 五、从课程项目走向生产

当前项目已经覆盖一条完整的学习路径：

```text
模型调用
  -> Runnable 与结构化输出
  -> RAG 与 LangGraph
  -> Tool / MCP / 多 Agent
  -> 持久化、队列、重试
  -> 安全、观测、预算
  -> 发布门禁、Smoke Test、综合验证
```

生产化还可以继续深入：

- 使用真实模型评估集做回归测试；
- 用 LangSmith 或 OpenTelemetry 追踪链路；
- 为每个工具设计权限和幂等键；
- 给 PostgreSQL 做备份和迁移管理；
- 建立灰度发布和自动回滚；
- 对多租户数据做完整的权限审计。

## 六、本步小结

第 63 课不是新增一个孤立 API，而是练习“把多个能力组合起来交付”。当代码、测试、发布门禁和文章都能复现时，一个学习项目才真正形成了可继续演进的基础。

运行全部课程可以使用：

```bash
uv run python main.py --step all
```

第 63 课完成后，当前 LangChain 入门主线的 1–63 课全部完成。

