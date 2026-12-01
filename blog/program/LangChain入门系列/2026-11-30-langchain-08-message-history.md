---
slug: /langchain/lesson-08-message-history
title: "LangChain入门: 08 LangGraph 与消息历史"
date: 2026-11-30
authors: peterlee
tags: [LangChain, LangGraph, AI, Python]
keywords: [LangChain入门, LangGraph, StateGraph, Checkpointer, thread_id]
description: "从最小图开始理解 LangGraph 节点、边、状态和多轮消息历史。"
---

如果每次调用模型都只传当前问题，模型不会自动记住上一轮内容。本课使用 LangGraph 和 Checkpointer 保存消息历史。

<!-- truncate -->

对应代码：[lesson_08_message_history.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_08_message_history.py)。

## 一、LangGraph 是什么

LangGraph 用“图”的方式编排应用流程：

```text
节点 Node：执行一段逻辑
边 Edge：决定下一步走向
状态 State：节点之间传递的数据
```

最简单的图：

```text
START → chat → END
```

它表示：

1. 从开始节点进入
2. 执行 chat
3. 执行结束

## 二、创建最小对话图

```python
from langchain_core.messages import SystemMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph


def build_conversation_graph(model):
    def call_model(state: MessagesState):
        messages = [
            SystemMessage(
                content="你是一位耐心的 LangChain 老师。"
            ),
            *state["messages"],
        ]
        response = model.invoke(messages)
        return {"messages": [response]}

    graph = StateGraph(MessagesState)
    graph.add_node("chat", call_model)
    graph.add_edge(START, "chat")
    graph.add_edge("chat", END)

    return graph.compile(
        checkpointer=InMemorySaver()
    )
```

## 三、节点和边

```python
graph.add_node("chat", call_model)
```

注册一个名字为 chat 的节点。

```python
graph.add_edge(START, "chat")
```

表示从开始进入 chat。

```python
graph.add_edge("chat", END)
```

表示 chat 执行后结束。

注意：START 和 END 是图的特殊标记，不是普通节点函数。

## 四、MessagesState

MessagesState 是 LangGraph 提供的一个状态结构，内部重点保存：

```python
{
    "messages": [...]
}
```

它适合聊天应用，因为每次节点返回：

```python
return {"messages": [response]}
```

LangGraph 会把新的消息加入状态。

## 五、Checkpointer 和 thread_id

编译时加入 Checkpointer：

```python
graph = graph.compile(
    checkpointer=InMemorySaver()
)
```

调用时提供会话 ID：

```python
config = {
    "configurable": {
        "thread_id": "lesson-8"
    }
}
```

第一次调用：

```python
graph.invoke(
    {"messages": [HumanMessage(content="Runnable 是什么？")]},
    config=config,
)
```

第二次调用仍然使用同一个 thread_id：

```python
graph.invoke(
    {"messages": [HumanMessage(content="你还记得刚才的问题吗？")]},
    config=config,
)
```

LangGraph 就可以找到上一轮的状态。

可以把 thread_id 理解成：

```text
用户 A 的会话抽屉
用户 B 的会话抽屉
```

不同用户使用不同 ID，消息不会混在一起。

## 六、Checkpointer 不等于永久数据库

本项目使用：

```python
InMemorySaver()
```

它只保存在当前 Python 进程的内存中，程序退出后数据就消失。

生产项目可以使用数据库型 Checkpointer，把状态保存到 PostgreSQL、Redis 等持久化存储中。

## 七、运行本课代码

```bash
uv run python main.py --step 8 \
  --question "请解释什么是 LangGraph。"
```

你会看到两轮回答以及消息数量变化。

## 八、初学者最容易混淆的地方

### 每次调用图都会执行节点吗？

会。每次调用都会按照当前图的入口重新运行节点；Checkpointer 保存的是状态，不是把旧节点的结果直接当成新回答。

### MessagesPlaceholder 会自动保存历史吗？

不会。它只负责把传入的消息列表插入 Prompt。真正保存历史的是 Python 列表、LangGraph 状态或 Checkpointer。

下一课我们先实现一个最小 RAG，理解检索增强生成的基本流程。

