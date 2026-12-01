---
slug: /langchain/lesson-37-budget-control
title: "LangChain入门: 37 控制 Agent 的调用次数、Token 和成本"
date: 2026-12-01
authors: peterlee
tags: [LangChain, Agent, AI, 成本控制, Token]
keywords: [LangChain入门, Agent预算, Token预算, 调用次数, 成本控制, BudgetExceeded]
description: "为模型调用设置次数和 Token 上限，防止 Agent 无限循环、重试风暴和成本失控。"
---

Agent 的能力越强，越不能让它无限调用模型和工具。

一次请求可能因为循环、重试或错误规划，连续调用很多次模型。

第 37 步给每个请求增加预算：

- 最多调用多少次；
- 最多使用多少 Token；
- 超出预算后如何安全停止。

<!-- truncate -->

对应代码：[lesson_37_budget_control.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_37_budget_control.py)。

## 一、为什么需要预算

没有预算的 Agent 可能出现：

- 条件边错误导致无限循环；
- 工具失败后重复重试；
- Prompt Injection 诱导大量调用；
- 多 Agent 互相触发；
- 上游接口异常造成重试风暴。

预算是一道熔断器：

```text
正常执行
  ↓
检查预算
  ↓
允许调用
  ↓
记录使用量
  ↓
超过上限 → 停止
```

## 二、限制调用次数

```python
@dataclass
class UsageBudget:
    max_calls: int = 3
    calls: int = 0

    def reserve_call(self):
        if self.calls >= self.max_calls:
            raise BudgetExceeded("调用次数超限")
        self.calls += 1
```

调用模型前先 reserve，不能等调用完成后再判断，因为那时成本已经发生了。

## 三、记录 Token 使用量

LangChain 的模型响应通常可能包含 usage_metadata：

```python
usage = getattr(
    response,
    "usage_metadata",
    None,
) or {}

used_tokens = usage.get(
    "total_tokens",
    0,
)
```

如果模型没有返回 Token 统计，学习代码使用一个字符数估算作为 fallback：

```python
if used_tokens <= 0:
    used_tokens = max(
        1,
        len(str(response.content)) // 4,
    )
```

生产系统应该优先使用模型服务返回的真实 usage，而不是估算值。

## 四、预算超限后的处理

```python
try:
    response = invoke_with_budget(
        model,
        messages,
        budget,
    )
except BudgetExceeded:
    response = "本次任务已达到资源预算，请缩小问题范围。"
```

不要把 Python traceback 直接返回给用户。预算超限通常是系统主动保护，不应该被当作未知崩溃。

## 五、预算和递归限制的区别

LangGraph 的 recursion_limit 主要限制图执行的递归深度。

调用预算可以限制：

- 模型调用次数；
- 工具调用次数；
- Token；
- 金额；
- 总耗时。

它们应该组合使用：

```text
图递归限制：防止流程结构失控
工具超时：防止单次调用卡住
调用预算：防止总资源失控
速率限制：防止单位时间请求过多
```

## 六、本步小结

预算控制的本质是把“无限可能”变成“有限可控”：

```text
限制次数
  + 限制 Token
  + 限制时间
  + 限制并发
  = 可预测的 Agent
```

