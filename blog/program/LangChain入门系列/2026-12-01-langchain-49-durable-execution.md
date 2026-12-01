---
slug: /langchain/lesson-49-durable-execution
title: "LangChain入门: 49 Durable Execution 与流程恢复"
date: 2026-12-01
authors: peterlee
tags: [LangChain, LangGraph, Durable Execution, PostgreSQL, Checkpointer]
keywords: [LangChain入门, Durable Execution, LangGraph Checkpointer, PostgreSQL, thread_id, interrupt, Command]
description: "从内存暂停恢复升级到 PostgreSQL Checkpointer，理解 LangGraph 如何在进程重启后继续执行长流程。"
---

第 38 步已经学习过 interrupt 和 Command，可以让流程暂停后恢复。

但如果程序进程真的退出，InMemorySaver 中的状态也会消失。

第 49 步使用 PostgreSQL Checkpointer，让 LangGraph 的线程状态真正持久化。

<!-- truncate -->

对应代码：[lesson_49_durable_execution.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_49_durable_execution.py)。

## 一、什么是 Durable Execution

Durable Execution 可以翻译成“可持久化执行”。

普通函数的执行状态只存在于当前进程：

```text
程序运行
  ↓
内存保存状态
  ↓
进程退出
  ↓
状态消失
```

可持久化执行会把关键状态保存到数据库：

```text
程序运行
  ↓
Checkpoint 保存到 PostgreSQL
  ↓
进程退出或服务重启
  ↓
使用同一个 thread_id 继续执行
```

这对于审批流程、报告生成、批量任务和人工确认非常重要。

## 二、第 38 步和第 49 步的区别

第 38 步使用：

```python
from langgraph.checkpoint.memory import InMemorySaver

checkpointer = InMemorySaver()
```

它适合：

- 快速学习；
- 单元测试；
- 临时演示；
- 不需要跨进程恢复的场景。

第 49 步使用：

```python
from langgraph.checkpoint.postgres import PostgresSaver

with PostgresSaver.from_conn_string(settings.postgres_dsn) as checkpointer:
    checkpointer.setup()
    graph = build_durable_graph(checkpointer)
```

它会把 Checkpoint 写入 PostgreSQL，因此可以跨越进程重启。

## 三、安装依赖

项目中已经加入：

```text
langgraph-checkpoint-postgres
psycopg[binary]
```

第 41 步已经安装 psycopg，本步新增 PostgreSQL Checkpointer：

```bash
uv add langgraph-checkpoint-postgres
```

依赖版本会写入 pyproject.toml 和 uv.lock，其他人可以用 uv sync 安装同样的环境。

## 四、数据库配置

不要把密码直接写入 Python 文件，使用 .env：

```ini
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5432
POSTGRES_USER=你的PostgreSQL用户
POSTGRES_PASSWORD=你的PostgreSQL密码
POSTGRES_DB=postgres
```

项目中的 Settings 会把这些字段组合成 PostgreSQL DSN。

业务代码只使用 settings.postgres_dsn，不需要知道密码如何拼接。

## 五、构建一个可暂停的图

先定义状态：

```python
class DurableWorkflowState(TypedDict, total=False):
    task: str
    status: str
    result: str
```

然后创建三个节点：

```python
def prepare(state):
    return {"status": "waiting_for_approval"}

def wait_for_approval(state):
    decision = interrupt({
        "type": "durable-execution-approval",
        "task": state["task"],
        "message": "任务已经准备好，是否继续执行？",
    })

    if not decision.get("approved", False):
        return {"status": "cancelled"}

    return {"status": "running"}

def finish(state):
    if state["status"] == "cancelled":
        return {"result": "任务被用户取消"}

    return {
        "status": "completed",
        "result": f"任务已完成：{state['task']}",
    }
```

节点关系是：

```text
START
  ↓
prepare
  ↓
wait_for_approval ── interrupt
  ↓
finish
  ↓
END
```

interrupt 会暂停图的执行，并把需要展示给用户的信息保存到 Checkpoint。

## 六、thread_id 为什么重要

调用图时要传入 thread_id：

```python
config = {
    "configurable": {
        "thread_id": "report-task-001"
    }
}

paused = graph.invoke(
    {"task": "生成周报"},
    config,
)
```

thread_id 就像这次流程的唯一编号。

LangGraph 根据它找到之前的 Checkpoint。如果换了一个 thread_id，LangGraph 会认为这是一个全新的流程。

因此：

```text
同一个 thread_id = 恢复旧流程
新的 thread_id = 创建新流程
```

在真实业务中，thread_id 通常会和租户 ID、用户 ID、任务 ID 组合，避免不同用户互相读取状态。

## 七、模拟进程重启

暂停后，先关闭第一个 Checkpointer：

```python
with PostgresSaver.from_conn_string(settings.postgres_dsn) as checkpointer:
    checkpointer.setup()
    graph = build_durable_graph(checkpointer)
    paused = graph.invoke({"task": "生成周报"}, config)

# 这里模拟进程结束，连接已经关闭
```

稍后重新创建 Checkpointer，并使用同一个 config：

```python
with PostgresSaver.from_conn_string(settings.postgres_dsn) as checkpointer:
    graph = build_durable_graph(checkpointer)
    resumed = graph.invoke(
        Command(resume={"approved": True}),
        config,
    )
```

注意，这里重新创建了 Graph，也重新打开了数据库连接，但流程仍然可以继续。

这就是本步最重要的实验。

## 八、实际运行

运行：

```bash
uv run python main.py --step 49 --question "生成一份 LangGraph 学习周报"
```

可以看到：

```text
持久化后端: ServBay PostgreSQL Checkpointer
暂停状态: waiting_for_approval
恢复状态: completed
任务已完成：生成一份 LangGraph 学习周报
```

PostgreSQL Checkpointer 会自动创建 checkpoints、checkpoint_blobs 和 checkpoint_writes 等表，用来保存图状态、数据块和写入记录。

## 九、生产环境还要注意什么

Checkpoint 能保存流程状态，但不代表业务天然安全。

还需要考虑：

1. 外部工具调用是否幂等，恢复时不能重复扣款或重复发消息；
2. 长时间暂停的 Checkpoint 是否需要过期清理；
3. thread_id 是否包含租户隔离信息；
4. 数据库连接池和事务是否配置合理；
5. 恢复失败后是否进入人工处理或死信队列；
6. 敏感输入是否需要加密或脱敏。

数据库解决的是“状态不丢失”，并不会自动解决业务副作用。

## 十、本步小结

本步记住四个关键词：

```text
Checkpointer：保存 LangGraph 状态
PostgreSQL：跨进程持久化
thread_id：定位同一条流程
Command(resume=...)：恢复暂停流程
```

第 38 步解决了“流程可以暂停”。

第 49 步进一步解决了“程序重启后流程仍然可以继续”。

## 十一、练习题

1. 把 approved=True 改成来自真实 HTTP 请求的用户选择；
2. 使用不同 thread_id 运行两条互不影响的流程；
3. 查询 PostgreSQL 的 checkpoints 表，观察同一 thread_id 的记录；
4. 给流程增加 retry_count 字段，限制恢复次数；
5. 思考一个发送邮件工具恢复时如何保证幂等。

