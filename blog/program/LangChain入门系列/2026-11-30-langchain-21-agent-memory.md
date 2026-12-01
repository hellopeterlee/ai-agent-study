---
slug: /langchain/lesson-21-agent-memory
title: "LangChain入门: 21 Agent 记忆与多轮会话"
date: 2026-11-30
authors: peterlee
tags: [LangChain, LangGraph, AI, Agent, Memory]
keywords: [LangChain入门, Agent Memory, Checkpointer, thread_id, 多轮会话]
description: "从零理解 LangGraph Agent 的记忆：使用 Checkpointer 和 thread_id 保存多轮对话，并实现会话隔离。"
---

第 20 步我们已经完成了一个可以循环调用工具的 Agent：

<!-- truncate -->

对应代码：[lesson_21_agent_memory.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_21_agent_memory.py)。

```text
START → agent → tools → agent → END
```

但是，如果程序处理完一次请求就结束，下一次请求还能记住上一次发生的事情吗？

例如：

```text
用户：请查询北京的天气。
Agent：北京晴天，12 到 24 摄氏度。

用户：那上海呢？
Agent：上海多云，16 到 22 摄氏度。
```

第二句话里的“那”依赖上一轮上下文。Agent 必须知道上一轮讨论的是天气，才能正确理解问题。

第 21 步学习 LangGraph 的会话记忆，重点掌握：

- Checkpointer 保存什么
- thread_id 如何区分不同会话
- 同一个 thread_id 为什么能保留历史
- 新 thread_id 为什么没有旧消息
- InMemorySaver 适合什么场景
- 生产环境为什么需要持久化存储

## 一、普通变量为什么不能当会话记忆

初学者可能会这样写：

```python
history = []

history.append("用户：请查询北京的天气")
history.append("Agent：北京是晴天")
```

看起来可以保存历史，但它有很多问题：

- 多个用户会共用同一个列表
- 程序重启后历史全部消失
- 代码中的每个节点都要手动传递 history
- 很难知道某条消息属于哪个会话
- Agent 中断后无法恢复之前的执行状态

LangGraph 的做法是把状态交给 Checkpointer 管理：

```text
Agent 图运行
  ↓
产生新的状态
  ↓
Checkpointer 按 thread_id 保存
  ↓
下一次使用同一个 thread_id
  ↓
恢复之前的状态
```

因此，Agent 的记忆不是模型自己“记住了”，而是程序保存了历史状态，并在下一次调用模型时重新传给它。

## 二、Checkpointer 是什么

Checkpointer 可以翻译成“检查点保存器”。

在 LangGraph 中，它负责保存图执行过程中的状态。对于本课的 Agent，最重要的状态就是：

```python
{
    "messages": [
        HumanMessage(...),
        AIMessage(...),
        ToolMessage(...),
        AIMessage(...),
    ]
}
```

第 20 步使用了：

```python
from langgraph.checkpoint.memory import InMemorySaver

graph = graph.compile(checkpointer=InMemorySaver())
```

这表示：

- 图每次运行后保存状态
- 状态暂时放在当前 Python 进程的内存中
- 通过 thread_id 找到对应会话
- Python 进程退出后，内存中的状态消失

InMemorySaver 非常适合学习，因为不需要数据库配置。

## 三、thread_id 是什么

thread_id 可以理解为“会话 ID”。

例如：

```python
config = {
    "configurable": {
        "thread_id": "user-a-session-001"
    }
}
```

第一次调用：

```python
graph.invoke(
    {"messages": [HumanMessage(content="请查询北京的天气")]},
    config,
)
```

LangGraph 会把这轮产生的消息保存到 user-a-session-001 中。

第二次仍然使用同一个 config：

```python
graph.invoke(
    {"messages": [HumanMessage(content="那上海呢？")]},
    config,
)
```

LangGraph 会先找到 user-a-session-001 的历史消息，再把第二个问题追加进去。

可以把它画成：

```text
thread_id = user-a-session-001

第 1 轮：
HumanMessage：请查询北京的天气
AIMessage：调用 get_weather
ToolMessage：北京天气结果
AIMessage：北京今天晴天

第 2 轮：
HumanMessage：那上海呢？
AIMessage：调用 get_weather(city="上海")
ToolMessage：上海天气结果
AIMessage：上海今天多云
```

## 四、同一个 thread_id 才是同一个会话

同一个 thread_id：

```python
config_a = {
    "configurable": {
        "thread_id": "user-a"
    }
}
```

代表同一段会话。

换一个 thread_id：

```python
config_b = {
    "configurable": {
        "thread_id": "user-b"
    }
}
```

代表另一段完全独立的会话。

关系如下：

```text
user-a
  ├─ 北京天气
  ├─ 那上海呢？
  └─ 明天呢？

user-b
  ├─ 什么是 RAG？
  └─ RAG 和 Agent 有什么区别？
```

如果把所有用户都设置成同一个 thread_id，就会出现严重问题：用户 A 的历史可能被用户 B 看见。

因此，生产系统生成 thread_id 时，要确保：

- 每个用户或会话都有唯一 ID
- 不同租户之间不能复用 ID
- ID 不要直接暴露敏感信息
- 查询历史时要检查当前用户是否有权限

## 五、同一个图实例也很重要

下面这种写法可以保存记忆：

```python
graph = build_agent_graph(model)

config = {
    "configurable": {
        "thread_id": "user-a"
    }
}

graph.invoke(
    {"messages": [HumanMessage(content="请查询北京的天气")]},
    config,
)

graph.invoke(
    {"messages": [HumanMessage(content="那上海呢？")]},
    config,
)
```

关键是：两次调用使用的是同一个 graph。

不要每次请求都重新创建图：

```python
# 不推荐：每次请求都重新创建 graph 和 InMemorySaver
def handle_request(question: str):
    graph = build_agent_graph(model)
    return graph.invoke(...)
```

因为 build_agent_graph 中创建了新的 InMemorySaver。每次新建保存器，之前的内存也就不在了。

更合理的方式是：

```python
# 程序启动时创建一次
graph = build_agent_graph(model)


def handle_request(question: str, thread_id: str):
    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }
    return graph.invoke(
        {"messages": [HumanMessage(content=question)]},
        config,
    )
```

Web 服务中通常会在应用启动阶段初始化模型、工具和图，然后每个请求只传入不同的 thread_id。

## 六、查看当前会话状态

运行之后，可以使用 get_state 查看某个会话的最新快照：

```python
snapshot = graph.get_state(config)

print(snapshot.values)
```

对于本课的 Agent，重点查看 messages：

```python
messages = snapshot.values.get("messages", [])

print(f"消息数量：{len(messages)}")
for message in messages:
    print(type(message).__name__, message.content)
```

如果某个 thread_id 从来没有运行过，快照中可能还没有 messages 键。因此更安全的写法是：

```python
messages = snapshot.values.get("messages", [])
```

而不是直接假设：

```python
messages = snapshot.values["messages"]
```

## 七、本课完整代码

本课源码是：

```text
lessons/lesson_21_agent_memory.py
```

完整代码如下：

```python
from typing import Any

from langchain_core.messages import HumanMessage

from schemas import SyncChatRequest

from .lesson_20_langgraph_agent import build_agent_graph


def run(model: Any, request: SyncChatRequest) -> None:
    graph = build_agent_graph(model)
    config = {
        "configurable": {"thread_id": "lesson-21-user-a"},
        "recursion_limit": 8,
    }

    questions = [request.question, "那上海呢？"]
    for turn, question in enumerate(questions, start=1):
        print(f"第 {turn} 轮：{question}")

        result = graph.invoke(
            {"messages": [HumanMessage(content=question)]},
            config,
        )
        print(f"Agent 回答：{result['messages'][-1].content}")

        snapshot = graph.get_state(config)
        message_count = len(snapshot.values["messages"])
        print(f"当前会话消息数量：{message_count}")

    new_thread_config = {
        "configurable": {"thread_id": "lesson-21-user-b"},
        "recursion_limit": 8,
    }
    new_snapshot = graph.get_state(new_thread_config)
    print(
        "新会话消息数量："
        f"{len(new_snapshot.values.get('messages', []))}"
    )
```

这段代码的核心是：

```python
questions = [request.question, "那上海呢？"]
```

准备两轮问题。

```python
graph.invoke(
    {"messages": [HumanMessage(content=question)]},
    config,
)
```

两次都使用同一个 config，因此使用同一个 thread_id。

```python
snapshot = graph.get_state(config)
```

查看当前会话已经保存了多少消息。

```python
new_thread_config = {
    "configurable": {
        "thread_id": "lesson-21-user-b"
    }
}
```

换一个 thread_id 后，它就是新会话，不会看到 user-a 的历史。

## 八、运行第 21 步

在项目根目录执行：

```bash
uv run python main.py --step 21 --question "请查询北京的天气"
```

或者：

```bash
.venv/bin/python main.py --step 21 --question "请查询北京的天气"
```

你会看到类似输出：

```text
=== 第 21 步：Agent 记忆与多轮会话 ===

--- 第 1 轮用户问题 ---
请查询北京的天气
Agent 回答：北京今天晴天
当前 thread_id 的消息数量：4

--- 第 2 轮用户问题 ---
那上海呢？
Agent 回答：上海今天多云
当前 thread_id 的消息数量：8

新 thread_id 的历史消息数量：0
```

为什么第一轮是 4 条消息？

因为一次 Tool Calling 通常会产生：

1. HumanMessage：用户问题
2. AIMessage：模型提出工具调用
3. ToolMessage：工具返回结果
4. AIMessage：模型最终回答

第二轮也会增加 4 条，所以消息数量从 4 变成 8。

## 九、Agent 记忆和普通聊天历史的区别

之前学习消息历史时，我们也接触过聊天记录。它们有联系，但关注点不同。

普通聊天历史主要关注：

```text
把用户消息和模型消息传给下一次调用
```

Agent 记忆除了保存聊天内容，还保存：

- Agent 是否调用了工具
- 调用了哪个工具
- 工具参数是什么
- 工具返回了什么
- 图当前执行到了哪个节点
- 是否可以从中断处继续

所以可以这样理解：

```text
聊天历史：让模型知道之前聊了什么
Agent Checkpointer：让图知道之前执行到哪里
```

对于简单聊天，消息历史可能已经足够；对于有工具、分支和循环的 Agent，需要保存完整图状态。

## 十、InMemorySaver 的限制

InMemorySaver 很适合本地学习，但不要直接当作生产记忆系统。

它的限制包括：

### 1. 进程重启后丢失

如果 Python 服务重启，内存中的会话就没有了。

### 2. 多进程之间不共享

如果 Web 服务启动了多个进程，一个请求落到进程 A，下一次落到进程 B，B 可能找不到 A 的内存状态。

### 3. 不适合长期保存

会话越来越多时，内存会持续增长。

### 4. 没有方便的后台管理

生产环境通常需要查询、删除、过期清理和权限控制。

因此，生产环境要根据项目选择持久化 Checkpointer，并考虑：

- 数据库连接
- 会话过期时间
- 用户权限
- 数据加密
- 备份和恢复
- 大消息的压缩或裁剪

## 十一、历史消息不能无限增长

即使使用了持久化数据库，消息也不能无限追加。

历史过长会带来：

- Prompt 变大
- 请求成本增加
- 响应速度变慢
- 模型注意力被旧消息分散
- 超过上下文窗口

常见处理方式有：

### 1. 保留最近 N 轮

只把最近的消息传给模型。

### 2. 压缩旧消息

把很早的对话总结成一条 SummaryMessage。

### 3. 重要信息单独存储

例如用户偏好、项目配置、姓名等，不要完全依赖聊天记录。

### 4. 按任务切换 thread_id

不同任务使用不同会话，避免所有内容混在一起。

## 十二、常见问题

### 1. 为什么同一个 thread_id 仍然没有记忆

常见原因：

- 每次请求重新创建了 graph
- 每次请求重新创建了 InMemorySaver
- thread_id 拼写不一致
- config 没有放在 configurable 下
- 使用了不同的服务进程
- 使用的是没有 Checkpointer 的图

正确写法：

```python
config = {
    "configurable": {
        "thread_id": "user-a"
    }
}
```

### 2. thread_id 可以写成用户姓名吗

不推荐直接使用姓名。更好的方式是使用不可预测或内部生成的会话 ID：

```python
thread_id = "session-8f4d2e1a"
```

同时在数据库中保存“会话 ID 属于哪个用户”，查询时再做权限校验。

### 3. 新 thread_id 为什么没有 messages

因为这个会话还没有运行过：

```python
snapshot.values.get("messages", [])
```

返回空列表是正常现象。

### 4. Checkpointer 会自动把记忆交给模型吗

Checkpointer 只负责保存和恢复图状态。真正把消息传给模型的，是 agent 节点：

```python
response = model_with_tools.invoke(state["messages"])
```

如果你在节点中没有使用恢复后的 messages，模型仍然看不到历史。

## 十三、本课小练习

### 练习 1：使用第三轮问题

把 questions 改成：

```python
questions = [
    "请查询北京的天气",
    "那上海呢？",
    "哪个城市更适合带孩子出门？",
]
```

观察第三轮如何使用前两轮的天气结果。

### 练习 2：测试会话隔离

分别使用 user-a 和 user-b，观察两个会话的消息数量是否互不影响。

### 练习 3：重启程序

运行一次第 21 步后，停止程序，再重新运行。观察 InMemorySaver 的历史是否还存在。

你会发现：程序重启后历史消失。这正是从内存 Checkpointer 迁移到持久化 Checkpointer 的原因。

## 十四、总结

这一课最重要的关系是：

```text
Checkpointer：保存状态
thread_id：定位会话
graph：必须复用
agent 节点：把历史消息传给模型
```

同一个 thread_id：

```text
第 1 轮 → 保存状态
第 2 轮 → 读取状态并追加新消息
第 3 轮 → 继续读取同一会话
```

换一个 thread_id：

```text
创建一段全新的会话
```

第 20 步解决了“Agent 如何循环调用工具”，第 21 步解决了“Agent 如何记住多轮会话”。下一步可以学习人工确认、暂停恢复和高风险工具的安全执行。

