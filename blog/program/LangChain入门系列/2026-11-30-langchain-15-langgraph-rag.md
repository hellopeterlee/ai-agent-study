---
slug: /langchain/lesson-15-langgraph-rag
title: "LangChain入门: 15 用 LangGraph 编排 RAG"
date: 2026-11-30
authors: peterlee
tags: [LangChain, LangGraph, RAG, Python]
keywords: [LangChain入门, LangGraph RAG, StateGraph, RAGState, Checkpointer]
description: "把问题改写、检索、回答和历史保存拆成 LangGraph 节点。"
---

第 14 步把历史感知 RAG 写成一条链。本课继续把这条链拆成多个 LangGraph 节点，观察状态如何在节点之间流动。

<!-- truncate -->

对应代码：[lesson_15_langgraph_rag.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_15_langgraph_rag.py)。

## 一、为什么使用 LangGraph

当 RAG 只有几行代码时，普通 LCEL 链已经足够：

```text
检索 → Prompt → 模型
```

但真实应用经常需要：

- 先改写问题
- 再检索
- 判断资料是否足够
- 不足时走兜底
- 保存会话状态
- 记录中间结果

这时用 LangGraph 表达流程会更清楚。

## 二、定义 RAGState

```python
class RAGState(TypedDict, total=False):
    question: str
    chat_history: list[BaseMessage]
    standalone_question: str
    documents: list[Document]
    context: str
    answer: str
```

状态就是节点之间共享的“工作台”。

每个节点可以读取已有字段，并返回需要更新的字段。

## 三、定义四个节点

本项目的图包含：

```text
rewrite_question
    把追问改写成独立问题

retrieve
    使用独立问题检索文档

answer
    根据历史和资料生成回答

save_turn
    把本轮问答写入历史
```

## 四、连接节点和边

```python
graph = StateGraph(RAGState)

graph.add_node("rewrite_question", rewrite_question)
graph.add_node("retrieve", retrieve)
graph.add_node("answer", answer)
graph.add_node("save_turn", save_turn)

graph.add_edge(START, "rewrite_question")
graph.add_edge("rewrite_question", "retrieve")
graph.add_edge("retrieve", "answer")
graph.add_edge("answer", "save_turn")
graph.add_edge("save_turn", END)
```

这张图表示：

```text
START
  ↓
改写问题
  ↓
检索资料
  ↓
生成回答
  ↓
保存本轮历史
  ↓
END
```

## 五、节点如何更新状态

改写节点：

```python
return {
    "standalone_question": standalone_question
}
```

检索节点：

```python
return {
    "documents": documents,
    "context": format_documents(documents),
}
```

回答节点：

```python
return {
    "answer": answer
}
```

节点不需要返回完整状态，只返回本节点新增或修改的字段。

## 六、Checkpointer 保存多轮状态

```python
graph = graph.compile(
    checkpointer=InMemorySaver()
)

config = {
    "configurable": {
        "thread_id": "lesson-15"
    }
}
```

第一次调用：

```python
graph.invoke(
    {"question": "RunnableParallel 是什么？"},
    config=config,
)
```

第二次仍然使用同一个 thread_id：

```python
graph.invoke(
    {"question": "它和 RunnableLambda 有什么区别？"},
    config=config,
)
```

第二次调用时，图可以从 Checkpointer 中恢复第一轮历史。

## 七、为什么要检查可选状态字段

LangGraph 节点返回的是部分状态，所以项目使用 total=False。读取字段时需要确认它确实存在：

```python
def require_state_value(state, key):
    value = state.get(key)
    if value is None:
        raise RuntimeError(
            f"LangGraph 状态缺少必需字段: {key}"
        )
    return value
```

这既能消除类型检查警告，也能在状态异常时给出清晰错误。

## 八、运行本课代码

```bash
uv run python main.py --step 15 \
  --question "RunnableParallel 是什么？"
```

你会看到两轮独立检索问题、回答和历史消息数量。

下一课会给图增加条件分支和资料不足兜底。

