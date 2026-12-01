---
slug: /langchain/lesson-71-health-readiness
title: "LangChain入门: 71 Agent Server健康检查与就绪门禁"
date: 2026-12-01
authors: peterlee
tags: [LangChain, Agent, 部署, 健康检查, Redis, PostgreSQL]
keywords: [LangChain入门, Agent Server, health check, readiness, Redis, PostgreSQL]
description: "学习区分存活检查和就绪检查，并用 Redis 与 PostgreSQL 的真实连接状态决定 Agent 是否可以接收请求。"
---

服务进程还活着，不代表它已经可以正常处理 Agent 请求。

例如 Python 进程存在，但 Redis 连接断了，或者 PostgreSQL 无法读取 Checkpoint，这时继续接收请求只会产生更多失败。

<!-- truncate -->

对应代码：[lesson_71_health_readiness.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_71_health_readiness.py)。

## 一、存活和就绪

常见的两个概念：

- Liveness：进程还活着吗？
- Readiness：依赖都正常，可以接收请求吗？

第 71 课重点实现 Readiness。

## 二、定义检查结果

```python
@dataclass(frozen=True)
class HealthCheck:
    name: str
    ok: bool
    detail: str

@dataclass(frozen=True)
class ReadinessReport:
    ready: bool
    checks: tuple[HealthCheck, ...]
```

多个依赖的结果不能只返回一个异常，否则排查时不知道具体是 Redis 还是 PostgreSQL 出问题。

## 三、检查 Redis 和 PostgreSQL

```python
def build_readiness_report(redis_check, postgres_check):
    checks = (
        HealthCheck("redis", redis_check(), "队列与缓存连接正常"),
        HealthCheck("postgres", postgres_check(), "任务与检查点数据库连接正常"),
    )
    return ReadinessReport(
        ready=all(item.ok for item in checks),
        checks=checks,
    )
```

本课运行时会连接你本机 ServBay：

```bash
uv run python main.py --step 71 --question "检查服务状态"
```

典型输出：

```text
就绪状态: ready
redis: ok
postgres: ok
```

## 四、为什么测试要注入检查函数

测试不应该依赖真实数据库，所以函数接受 ```redis_check``` 和 ```postgres_check```：

```python
ready = build_readiness_report(
    lambda: True,
    lambda: True,
)
blocked = build_readiness_report(
    lambda: True,
    lambda: False,
)
```

这样可以稳定测试 ready 和 not-ready 两种分支。

## 五、和 Agent Server 的关系

Agent Server 通常还会管理：

- assistants；
- threads；
- runs；
- 检查点；
- 任务队列；
- 流式输出；
- 取消运行。

第 71 课只实现最小的就绪门禁，先理解“服务何时可以接收请求”。后续部署时，可以把这个报告接到 Kubernetes、宝塔监控或 Nginx 上游检查。

## 六、生产环境注意事项

健康检查不要打印密码、完整 DSN 或 API Key。

还要区分：

- 临时依赖失败是否允许降级；
- PostgreSQL 失败时是否允许只读；
- Redis 失败时是否允许绕过缓存；
- Checkpointer 失败时是否必须阻断请求。

不同服务的 readiness 规则可能不同。

## 七、本步小结

健康检查是生产 Agent 的入口保护。没有 readiness，发布系统无法知道“进程存在”和“服务可用”的区别。

第 71 课代码位于 ```lessons/lesson_71_health_readiness.py```。

