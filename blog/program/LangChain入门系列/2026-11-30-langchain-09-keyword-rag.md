---
slug: /langchain/lesson-09-keyword-rag
title: "LangChain入门: 09 第一个 RAG 与关键词检索"
date: 2026-11-30
authors: peterlee
tags: [LangChain, RAG, AI, Python]
keywords: [LangChain入门, RAG, Retrieve, Augment, Generate, 关键词检索]
description: "从零理解 RAG，并用关键词重合实现第一个本地知识库。"
---

RAG 的全称是 Retrieval-Augmented Generation，中文通常翻译为“检索增强生成”。它的核心思想是：先找到资料，再让模型根据资料回答。

<!-- truncate -->

对应代码：[lesson_09_keyword_rag.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_09_keyword_rag.py)。

## 一、为什么需要 RAG

普通调用是：

```text
问题 → 模型 → 答案
```

模型可能不知道你的私有文档，也可能使用过时知识。

RAG 变成：

```text
问题 → 检索资料 → 把资料放进 Prompt → 模型回答
```

模型不需要重新训练，只需要在回答前临时读取相关资料。

## 二、RAG 的三个阶段

```text
Retrieve：检索
Augment：增强 Prompt
Generate：生成
```

举例：

```text
问题：RunnableParallel 是什么？
资料：RunnableParallel 会把一个输入交给多个分支。
回答：RunnableParallel 用于并行执行多个 Runnable 分支。
```

## 三、使用 Document 保存知识

```python
from langchain_core.documents import Document

KNOWLEDGE_BASE = [
    Document(
        page_content=(
            "RunnableLambda 可以把普通 Python 函数包装成 Runnable。"
        ),
        metadata={"source": "runnable.md"},
    ),
    Document(
        page_content=(
            "RunnableParallel 会把同一个输入同时交给多个 Runnable 分支。"
        ),
        metadata={"source": "runnable.md"},
    ),
]
```

page_content 是正文，metadata 是来源、主题、时间等附加信息。

## 四、最小关键词检索

本项目先使用一个容易理解的基线算法：

```python
def retrieve_documents(question: str, limit: int = 2):
    question_terms = tokenize_terms(question)

    scored_documents = [
        (
            sum(
                term in document.page_content.lower()
                for term in question_terms
            ),
            index,
            document,
        )
        for index, document in enumerate(KNOWLEDGE_BASE)
    ]

    scored_documents.sort(
        key=lambda item: (-item[0], item[1])
    )

    return [
        document
        for score, _, document in scored_documents
        if score > 0
    ][:limit]
```

它会：

1. 提取问题中的关键词
2. 统计每个文档命中了多少关键词
3. 按命中数量排序
4. 返回前几个文档

## 五、把资料放入 Prompt

```python
def format_documents(documents):
    return "\n\n".join(
        f"[来源：{document.metadata['source']}]\n"
        f"{document.page_content}"
        for document in documents
    )
```

RAG Prompt：

```python
ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "只能根据提供的资料回答；资料不足时请说不知道。",
        ),
        (
            "human",
            "资料：\n{context}\n\n问题：{question}",
        ),
    ]
)
```

这样模型就能看到检索出来的上下文。

## 六、关键词检索的局限

问题：

```text
如何并行执行多个 Runnable？
```

资料：

```text
RunnableParallel 会把同一个输入同时交给多个 Runnable 分支。
```

虽然语义相近，但关键词可能不完全相同，因此关键词检索不一定找得到。

这就是下一课需要 Embedding 的原因。

## 七、运行本课代码

```bash
uv run python main.py --step 9 \
  --question "RunnableParallel 是什么？"
```

如果问题和知识库没有关系，模型应该根据 Prompt 拒绝编造：

```text
资料不足，我不知道。
```

## 八、本课小结

关键词 RAG 很适合入门，因为它让我们先理解 RAG 的骨架：

```text
问题
 → 检索
 → 格式化资料
 → 填入 Prompt
 → 模型回答
```

下一课会把关键词匹配升级为真正的语义 Embedding 检索。

