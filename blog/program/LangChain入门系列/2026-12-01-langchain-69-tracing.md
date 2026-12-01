---
slug: /langchain/lesson-69-tracing
title: "LangChain入门: 69 Agent Trace与Span可观测性"
date: 2026-12-01
authors: peterlee
tags: [LangChain, Agent, Trace, Span, 可观测性]
keywords: [LangChain入门, Agent Trace, Span, 链路追踪, 调用耗时, LangSmith]
description: "学习给 Agent 调用链增加 Trace 和 Span，定位检索、模型、工具调用中的耗时和失败。"
---

Agent 出错时，光看最终的“调用失败”远远不够。

我们还想知道：

- 哪个节点失败了？
- 检索花了多少时间？
- 模型调用是否超时？
- 工具返回了什么状态？
- 哪个租户产生了这次请求？

第 69 课实现最小的 Trace/Span 结构。

<!-- truncate -->

对应代码：[lesson_69_tracing.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_69_tracing.py)。

## 一、Trace 和 Span 的区别

可以把一次用户请求看成一条 Trace：

```text
Trace: 一次完整 Agent 请求
  ├── Span: retrieval
  ├── Span: model
  └── Span: tool_call
```

Trace 是全链路，Span 是其中一个步骤。

## 二、定义 TraceEvent

```python
@dataclass(frozen=True)
class TraceEvent:
    trace_id: str
    span_name: str
    status: str
    duration_ms: float
    metadata: dict[str, Any]
```

至少要记录：

- 唯一 ID；
- 步骤名称；
- 成功或失败；
- 持续时间；
- 业务 metadata。

## 三、使用上下文管理器记录 Span

```python
@contextmanager
def span(self, span_name, metadata=None):
    started = time.perf_counter()
    status = "ok"
    try:
        yield trace_id
    except Exception:
        status = "error"
        raise
    finally:
        self.events.append(...)
```

```finally``` 很重要。即使内部抛出异常，也应该把失败 Span 写下来。

## 四、把调用包装起来

```python
def traced_call(collector, name, fn):
    with collector.span(name, {"component": "agent"}):
        return fn()
```

以后可以把检索、模型和工具调用分别包装：

```python
answer = traced_call(
    collector,
    "retrieval",
    lambda: retrieve_documents(question),
)
```

## 五、运行示例

```bash
uv run python main.py --step 69 --question "解释 Trace 和 Span"
```

典型输出：

```text
Trace 事件数: 2
Span: retrieval | ok
Span: agent.run | ok
```

真实生产项目可以把这些事件发送到 LangSmith、OpenTelemetry 或日志平台。第 69 课的重点是先理解事件模型，再接远程平台。

## 六、哪些字段不要记录

Trace 不能成为敏感信息泄露渠道。不要直接记录：

- API Key；
- 密码；
- 完整身份证号；
- 私有文档全文；
- 未脱敏的用户隐私。

可以记录文档 ID、内容哈希、Token 数量和截断后的摘要。

## 七、本步小结

没有 Trace，Agent 像一个黑盒；有了 Trace，才能知道每一步发生了什么。先让每个节点有明确名字，再逐步增加耗时、Token、租户和错误信息。

第 69 课代码位于 ```lessons/lesson_69_tracing.py```。

