---
slug: /langchain/lesson-44-tool-idempotency
title: "LangChain入门: 44 工具幂等、事务与回滚"
date: 2026-12-01
authors: peterlee
tags: [LangChain, Agent, 工具调用, 事务, 幂等]
keywords: [LangChain入门, Tool Calling, 幂等键, 事务回滚, Outbox, 副作用工具]
description: "为下单、发消息等副作用工具增加幂等键、事务回滚和 Outbox 思想，避免 Agent 重试造成重复操作。"
---

Agent 工具一旦产生副作用，重复执行就可能造成真实损失。

例如重复创建订单、重复发送短信、重复扣款或重复发布内容。

第 44 步学习如何让副作用工具可以安全重试。

<!-- truncate -->

对应代码：[lesson_44_tool_idempotency.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_44_tool_idempotency.py)。

## 一、为什么 Agent 容易重复调用

重复调用可能来自用户重复点击、浏览器重试、网络响应丢失、Agent 自动重试、Worker 重复领取任务，或者服务端成功但客户端超时。

所以不能把“客户端只发送一次”当成保证。

## 二、使用幂等键

客户端为一次业务操作生成 idempotency_key：

```python
order = service.create_order(
    idempotency_key="request-1",
    user_id="user-a",
    item="课程",
)
```

服务端保存幂等键和结果：

```python
if idempotency_key in self.idempotency:
    return self.idempotency[idempotency_key]
```

相同请求再次到达时，直接返回第一次的结果，而不是重新创建。

## 三、事务和回滚

创建订单可能包含多个动作：

```text
写订单
  ↓
写 Outbox 事件
  ↓
提交
```

如果中间失败，就不能留下半个订单。本课用快照模拟回滚：

```python
orders_before = self.orders.copy()

try:
    self.orders[order_id] = order
    self.outbox.append(event)
except Exception:
    self.orders = orders_before
    raise
```

生产环境应使用数据库事务，而不是依赖 Python 字典快照。

## 四、Outbox 是什么

Outbox 表保存“已经提交但还需要异步发送”的事件：

```text
订单事务提交
  ↓
写入 outbox
  ↓
Worker 读取 outbox
  ↓
发送通知
  ↓
标记已发送
```

## 五、本步小结

副作用工具的可靠执行通常需要幂等键、数据库事务、Outbox、重试上限、操作审计和用户可见状态。

Agent 可以建议动作，但真正执行动作的服务必须具备这些工程保护。

