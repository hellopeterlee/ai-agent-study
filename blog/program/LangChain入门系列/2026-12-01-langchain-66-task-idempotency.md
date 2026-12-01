---
slug: /langchain/lesson-66-task-idempotency
title: "LangChain入门: 66 Task边界与幂等执行"
date: 2026-12-01
authors: peterlee
tags: [LangChain, LangGraph, Task, 幂等, 可靠性]
keywords: [LangChain入门, Task边界, 幂等键, 重试, 副作用, Durable Execution]
description: "理解 Agent 恢复和重试时为什么会重复执行，并用幂等键保护邮件、支付和数据库写入等副作用。"
---

Agent 运行中可能遇到网络断开、进程重启或人工暂停。

恢复时，某些步骤可能会再次执行。如果步骤包含发邮件、扣库存或创建订单，就可能产生重复副作用。

第 66 课用 Task 边界和幂等键解决这个问题。

<!-- truncate -->

对应代码：[lesson_66_task_idempotency.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_66_task_idempotency.py)。

## 一、什么是副作用

只计算结果的函数通常可以重复运行：

```python
total = 1 + 2
```

但下面的操作会改变外部世界：

- 发送邮件；
- 创建支付订单；
- 写入第三方系统；
- 扣减库存；
- 发布一条消息。

这些操作不能默认假设“执行两次也没关系”。

## 二、用 task_id 识别一次业务动作

第 66 课使用一个简单的账本：

```python
@dataclass
class TaskLedger:
    completed: dict[str, str] = field(default_factory=dict)

    def run_once(self, task_id, effect):
        previous = self.completed.get(task_id)
        if previous is not None:
            return TaskResult(task_id, previous, True)

        value = effect()
        self.completed[task_id] = value
        return TaskResult(task_id, value, False)
```

第一次执行时调用副作用；第二次使用相同的 ```task_id``` 时，直接返回第一次的结果。

## 三、运行结果

```text
第一次 replayed: False | 第二次 replayed: True
外部副作用实际执行次数: 1
```

```replayed=True``` 表示这次是重放结果，不是重新执行外部动作。

## 四、生产环境如何保存账本

本课使用内存字典是为了让概念简单。生产环境应该使用 PostgreSQL：

```sql
CREATE TABLE task_effects (
    task_id TEXT PRIMARY KEY,
    result JSONB NOT NULL,
    completed_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

执行流程可以是：

1. 用 ```task_id``` 尝试插入执行记录；
2. 插入成功，说明当前 Worker 获得执行权；
3. 插入冲突，读取已有结果；
4. 副作用成功后保存结果；
5. 失败时根据状态决定是否允许重试。

如果副作用本身支持幂等键，也要把同一个 key 传给第三方 API。

## 五、和 LangGraph 恢复的关系

LangGraph 可以恢复图状态，但它不会替你判断某个外部 API 是否已经执行过。

因此应该把昂贵或有副作用的步骤单独划成清晰边界，并配合：

- Task ID；
- 幂等键；
- 执行账本；
- 超时和重试策略；
- 审计日志。

## 六、本步小结

可靠 Agent 的关键不是“永远不重试”，而是“重试也不会造成重复业务结果”。

第 66 课代码位于 ```lessons/lesson_66_task_idempotency.py```。

