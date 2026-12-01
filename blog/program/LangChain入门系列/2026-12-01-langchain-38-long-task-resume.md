---
slug: /langchain/lesson-38-long-task-resume
title: "LangChain入门: 38 长任务暂停、保存与恢复"
date: 2026-12-01
authors: peterlee
tags: [LangChain, LangGraph, AI, Agent, 长任务, interrupt]
keywords: [LangChain入门, 长任务, interrupt, Command resume, Checkpointer, 任务恢复]
description: "使用 LangGraph interrupt 和 Command(resume) 暂停长任务，并在稍后从检查点继续执行。"
---

有些任务不可能在一次 HTTP 请求里完成。

例如：

- 生成大型报告；
- 等待人工审批；
- 等待外部系统回调；
- 等待用户补充资料；
- 执行耗时的数据处理。

第 38 步学习把任务暂停下来，保存当前状态，稍后再恢复。

<!-- truncate -->

对应代码：[lesson_38_long_task_resume.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_38_long_task_resume.py)。

## 一、长任务不能一直占用请求

普通请求通常希望几十秒内结束：

```text
请求开始
  ↓
调用模型
  ↓
返回结果
```

长任务更像：

```text
创建任务
  ↓
保存状态
  ↓
暂停等待
  ↓
用户或外部系统触发恢复
  ↓
继续执行
  ↓
写入最终结果
```

如果强行让一个 HTTP 请求一直等待，连接可能超时，服务资源也会被长期占用。

## 二、interrupt 暂停图

```python
def wait_for_resume(state):
    decision = interrupt(
        {
            "type": "long-task-confirmation",
            "task": state["task"],
            "message": "长任务已经准备好，是否继续执行？",
        }
    )
    return {"status": "running"}
```

第一次执行到 interrupt 时，图会暂停，并把当前状态交给 Checkpointer。

## 三、Command resume 恢复图

稍后用户确认：

```python
result = graph.invoke(
    Command(
        resume={"approved": True}
    ),
    config,
)
```

LangGraph 会从暂停位置继续，而不是从头重新运行所有节点。

## 四、任务状态应该如何设计

建议至少包含：

| 字段 | 含义 |
| --- | --- |
| task_id | 任务编号 |
| status | waiting、running、completed、failed、cancelled |
| created_at | 创建时间 |
| updated_at | 更新时间 |
| result | 最终结果或错误摘要 |
| thread_id | LangGraph 会话标识 |

不要只在内存里保存任务状态。进程重启或多实例部署时，应使用持久化数据库。

## 五、长任务 API 的常见接口

```text
POST /tasks
GET  /tasks/{task_id}
POST /tasks/{task_id}/resume
POST /tasks/{task_id}/cancel
```

这样前端可以创建任务、显示进度，并在用户操作后恢复或取消任务。

## 六、本步小结

长任务的核心是：

```text
保存状态
  + 明确状态机
  + 可暂停
  + 可恢复
  + 可取消
  = 不依赖长连接的 Agent
```

