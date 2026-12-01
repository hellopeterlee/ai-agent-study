---
slug: /langchain/lesson-14-history-aware-rag
title: "LangChain入门: 14 带聊天历史的 RAG"
date: 2026-11-30
authors: peterlee
tags: [LangChain, RAG, AI, Python]
keywords: [LangChain入门, History-aware RAG, MessagesPlaceholder, 问题改写]
description: "解决多轮对话中的指代问题，让 RAG 理解“它”“刚才”等追问。"
---

用户不会每次都把完整主题重复一遍：

```text
用户：RunnableParallel 是什么？
助手：它可以并行执行多个 Runnable 分支。
用户：它和 RunnableLambda 有什么区别？
```

第二句话中的“它”需要依赖历史。本课学习历史感知 RAG。

<!-- truncate -->

对应代码：[lesson_14_history_aware_rag.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_14_history_aware_rag.py)。

## 一、普通 RAG 的问题

普通 RAG 直接把当前问题拿去检索：

```python
documents = retriever.invoke(question)
```

如果 question 是：

```text
它和 RunnableLambda 有什么区别？
```

向量检索可能不知道“它”指什么，检索结果就会不准确。

## 二、解决方案：先改写问题

历史感知 RAG 分成两次处理：

```text
聊天历史 + 当前追问
        ↓
改写成独立问题
        ↓
使用独立问题检索
        ↓
结合历史和资料回答
```

例如：

```text
它和 RunnableLambda 有什么区别？
        ↓
RunnableParallel 和 RunnableLambda 有什么区别？
```

## 三、MessagesPlaceholder

问题改写 Prompt：

```python
from langchain_core.prompts import (
    ChatPromptTemplate,
    MessagesPlaceholder,
)

prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "请根据聊天历史，把当前问题改写成独立问题。"
            "只输出改写后的问题。",
        ),
        MessagesPlaceholder("chat_history"),
        ("human", "当前问题：{question}"),
    ]
)
```

调用时传入消息列表：

```python
{
    "chat_history": [
        HumanMessage(content="RunnableParallel 是什么？"),
        AIMessage(content="它可以并行执行多个 Runnable 分支。"),
    ],
    "question": "它和 RunnableLambda 有什么区别？",
}
```

MessagesPlaceholder 只负责把列表插入 Prompt，它本身不会保存历史。

## 四、问题改写链

```python
rewrite_chain = (
    build_question_rewrite_prompt()
    | model
    | StrOutputParser()
)

standalone_question = rewrite_chain.invoke(
    {
        "chat_history": chat_history,
        "question": question,
    }
)
```

因为最后加了 StrOutputParser，返回值是普通字符串：

```text
RunnableParallel 和 RunnableLambda 有什么区别？
```

## 五、历史感知回答链

检索完成后，回答 Prompt 仍然可以带着历史：

```python
answer_prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "只能根据提供的资料回答当前问题。"
            "资料不足时请明确说不知道。",
        ),
        MessagesPlaceholder("chat_history"),
        (
            "human",
            "资料：\n{context}\n\n当前问题：{question}",
        ),
    ]
)
```

这样模型既知道上下文，也能参考检索到的资料。

## 六、代码中的两个阶段

第一阶段：

```python
standalone_question = rewrite_question_for_retrieval(
    model,
    question,
    chat_history,
)
documents = retriever.invoke(standalone_question)
```

第二阶段：

```python
answer = answer_chain.invoke(
    {
        "chat_history": chat_history,
        "question": question,
        "context": format_documents(documents),
    }
)
```

注意，检索使用的是 standalone_question，回答时仍然可以展示用户原始问题。

## 七、运行本课代码

```bash
uv run python main.py --step 14 \
  --question "RunnableParallel 是什么？"
```

程序会自动模拟第二轮追问：

```text
它和 RunnableLambda 有什么区别？
```

然后打印改写后的独立问题。

## 八、这种方式的代价

历史感知 RAG 通常至少多一次模型调用：

```text
模型调用 1：改写问题
模型调用 2：根据资料生成答案
```

可以通过缓存、判断是否有指代词或只在有历史时改写来降低成本。

下一课会把这套流程拆成 LangGraph 节点。

