---
slug: /langchain/lesson-67-human-approval
title: "LangChain入门: 67 Human-in-the-loop生产审批"
date: 2026-12-01
authors: peterlee
tags: [LangChain, LangGraph, Human-in-the-loop, 审批, PostgreSQL]
keywords: [LangChain入门, interrupt, Command resume, 人工审批, LangGraph恢复, 幂等]
description: "使用 LangGraph interrupt 和 PostgreSQL Checkpointer 实现可暂停、可恢复、可审计的人机协作流程。"
---

当 Agent 要发送通知、修改订单或执行高风险工具时，不能让模型直接决定所有事情。

更稳妥的方式是：Agent 准备好动作，暂停等待人确认，确认后再执行副作用。

<!-- truncate -->

对应代码：[lesson_67_human_approval.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_67_human_approval.py)。

## 一、审批流程

第 67 课的流程是：

```text
START
  -> request_approval
  -> interrupt 等待人
  -> execute 或 reject
  -> END
```

```request_approval``` 节点只准备审批信息，不执行真正的外部动作。

## 二、使用 interrupt 暂停

```python
def request_approval(state):
    decision = interrupt({
        "type": "human-approval",
        "action": state["action"],
        "message": "请确认是否执行这个有副作用的动作",
    })
    return {
        "approved": bool(decision.get("approved", False))
    }
```

调用 ```interrupt``` 后，LangGraph 保存状态并把审批信息返回给调用方。

注意：恢复时节点可能从头重新执行，所以中断前的副作用必须幂等，最好把副作用放在审批之后。

## 三、使用 Command 恢复

第一次调用使用普通输入：

```python
paused = graph.invoke(
    {"action": "发送通知"},
    config,
)
```

审批完成后，使用同一个 ```thread_id``` 恢复：

```python
resumed = graph.invoke(
    Command(resume={"approved": True}),
    config,
)
```

```thread_id``` 是恢复原流程的关键。换一个 thread_id 就会创建一条全新的流程。

## 四、为什么使用 PostgreSQL Checkpointer

内存 Checkpointer 适合测试，但进程重启后状态会丢失。

本课优先使用 ServBay PostgreSQL：

```python
with PostgresSaver.from_conn_string(settings.postgres_dsn) as checkpointer:
    checkpointer.setup()
    graph = build_approval_graph(checkpointer)
    paused = graph.invoke({"action": action}, config)
    resumed = graph.invoke(
        Command(resume={"approved": True}),
        config,
    )
```

这样即使暂停后关闭当前连接，也可以使用同一个线程继续恢复。

## 五、拒绝分支

审批不是只有允许：

```python
def route(state):
    return "execute" if state.get("approved") else "reject"
```

如果用户拒绝，图进入 ```reject``` 节点，记录取消结果，而不是执行动作。

## 六、运行示例

```bash
uv run python main.py --step 67 --question "向客户发送重要通知"
```

典型输出：

```text
持久化后端: ServBay PostgreSQL Checkpointer
暂停结果包含中断: True
恢复状态: completed | 已执行：向客户发送重要通知
```

## 七、本步小结

Human-in-the-loop 不是简单地在代码中加一个“是否同意”的输入框，而是要同时考虑持久化、恢复、权限复核、幂等和审计。

第 67 课代码位于 ```lessons/lesson_67_human_approval.py```。

