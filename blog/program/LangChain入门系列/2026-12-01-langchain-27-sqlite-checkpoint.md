---
slug: /langchain/lesson-27-sqlite-checkpoint
title: "LangChain入门: 27 用 SQLite 持久化 LangGraph 对话状态"
date: 2026-12-01
authors: peterlee
tags: [LangChain, LangGraph, AI, Agent, SQLite, 持久化]
keywords: [LangChain入门, SQLite Checkpointer, SqliteSaver, thread_id, LangGraph持久化]
description: "从 InMemorySaver 过渡到 SQLite Checkpointer，理解 thread_id、检查点和跨进程恢复。"
---

前面几步使用的是：

<!-- truncate -->

对应代码：[lesson_27_sqlite_checkpoint.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_27_sqlite_checkpoint.py)。

```python
from langgraph.checkpoint.memory import InMemorySaver
```

它适合学习，因为代码简单、速度快。但它有一个明显缺点：程序一退出，内存里的状态就消失了。

如果用户刚刚和 Agent 聊了 20 轮，然后服务器重启，Agent 就完全不记得之前发生了什么。

第 27 步把 Checkpointer 换成 SQLite，让对话状态写入磁盘。

## 一、什么是 Checkpointer

可以把 LangGraph 的 Checkpointer 理解成“流程存档器”。

每次图运行到一个重要位置，LangGraph 都可以保存：

- 当前消息列表；
- 当前节点执行到哪里；
- 工具调用结果；
- 下一步应该执行什么；
- 这个会话使用的 thread_id。

示意图：

```text
第 1 次请求
    ↓
START → chat → END
    ↓
保存 thread_id=alice 的检查点

程序重启

第 2 次请求
    ↓
读取 thread_id=alice
    ↓
恢复以前的消息，再继续运行
```

## 二、InMemorySaver 和 SQLite 的区别

| Checkpointer | 数据保存在哪里 | 适合场景 |
| --- | --- | --- |
| InMemorySaver | Python 进程内存 | 学习、临时测试 |
| SqliteSaver | 本地 SQLite 文件 | 单机应用、学习项目、小型服务 |
| 其他数据库 Checkpointer | 数据库服务 | 多实例、生产环境 |

核心不是 SQLite 一定最好，而是要知道：图的状态需要一个可靠的存储位置。

## 三、安装依赖

本项目增加了 SQLite Checkpointer 依赖：

```bash
uv add langgraph-checkpoint-sqlite
```

安装后可以这样导入：

```python
from langgraph.checkpoint.sqlite import SqliteSaver
```

## 四、编译图时注入 Checkpointer

图的节点和边不需要知道数据保存在哪里：

```python
builder = StateGraph(MessagesState)
builder.add_node("chat", call_model)
builder.add_edge(START, "chat")
builder.add_edge("chat", END)
```

编译时才注入：

```python
with SqliteSaver.from_conn_string(
    "data/lesson_27_checkpoints.sqlite"
) as checkpointer:
    graph = builder.compile(checkpointer=checkpointer)
```

这就是一个很好的架构分层：

- Builder 负责描述流程；
- Checkpointer 负责保存状态；
- 编译阶段把两者组合起来。

## 五、thread_id 为什么重要

调用图时要传配置：

```python
config = {
    "configurable": {
        "thread_id": "lesson-27-persistent-thread"
    }
}
```

thread_id 就像聊天会话的主键。

同一个 thread_id：

```text
第一次请求：保存到 conversation-A
第二次请求：继续读取 conversation-A
```

换一个 thread_id 就会得到一条全新的对话。因此真实 Web 应用通常会把自己的会话 ID 映射成：

```python
thread_id = f"user-{user_id}-conversation-{conversation_id}"
```

注意：不要把未经处理的隐私信息直接放进 thread_id。

## 六、跨程序重启恢复

第 27 步故意把数据库连接打开和关闭两次：

```python
with SqliteSaver.from_conn_string(db_path) as checkpointer:
    graph = build_sqlite_graph(model, checkpointer)
    graph.invoke(
        {"messages": [HumanMessage(content="你好")]},
        config,
    )

print("程序退出或连接关闭")

with SqliteSaver.from_conn_string(db_path) as checkpointer:
    graph = build_sqlite_graph(model, checkpointer)
    result = graph.invoke(
        {"messages": [HumanMessage(content="请总结刚才的内容")]},
        config,
    )
```

第二次虽然重新创建了图和数据库连接，但仍然使用相同的 thread_id 和 SQLite 文件，所以可以读到第一次的消息。

## 七、如何查看当前状态

```python
state = graph.get_state(config)

print(state.values["messages"])
print(state.next)
```

get_state 适合调试和管理后台：

- 查看会话当前消息；
- 检查图是否暂停；
- 判断下一步节点；
- 做人工审批前的状态展示。

不要把整个状态对象无脑打印到生产日志里，因为消息中可能包含用户隐私或工具参数。

## 八、SQLite 适合生产吗

要区分“生产环境中的单实例”和“多实例集群”。

SQLite 的优点：

- 不需要单独安装数据库服务器；
- 文件复制和备份方便；
- 适合单机服务；
- 适合学习 Checkpointer 的工作原理。

SQLite 的限制：

- 并发写入能力有限；
- 多台服务器不能自然共享同一个本地文件；
- 文件权限和备份需要自己管理；
- 大规模会话不适合无限增长。

如果应用要水平扩展，就要评估更适合的持久化后端，并考虑连接池、过期会话清理、用户数据隔离、备份恢复、加密和访问权限。

## 九、如何运行

```bash
uv run python main.py --step 27 \
  --question "请解释 LangGraph 的 Checkpointer"
```

运行后项目会生成：

```text
data/lesson_27_checkpoints.sqlite
```

第二次运行相同步骤时，同一个示例 thread_id 会继续累积历史。学习时可以查看数据库文件是否存在，但不要把真实用户对话数据库提交到 Git。

## 十、本步小结

第 20、21 步解决了“Agent 如何循环和记忆”。

第 27 步进一步解决：

```text
内存记忆
  → 文件持久化
  → 程序重启后恢复
  → 根据 thread_id 隔离会话
```

当你要做聊天机器人、客服 Agent 或长流程任务时，Checkpointer 是 LangGraph 中非常重要的基础设施。

