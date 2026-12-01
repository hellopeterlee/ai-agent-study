---
slug: /langchain/lesson-12-retriever-mmr
title: "LangChain入门: 12 Retriever 与 MMR 检索"
date: 2026-11-30
authors: peterlee
tags: [LangChain, RAG, Chroma, Python]
keywords: [LangChain入门, Retriever, MMR, similarity_search, fetch_k]
description: "理解 VectorStore 和 Retriever 的区别，并学习 MMR 如何减少重复资料。"
---

前面我们直接调用 similarity_search。本课把检索能力抽象成 Retriever，并学习 MMR 检索。

<!-- truncate -->

对应代码：[lesson_12_retriever_mmr.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_12_retriever_mmr.py)。

## 一、VectorStore 和 Retriever 的区别

VectorStore 是向量存储和搜索能力：

```python
documents = vector_store.similarity_search(
    question,
    k=2,
)
```

Retriever 是一个更统一的“检索器”接口：

```python
retriever = vector_store.as_retriever(
    search_kwargs={"k": 2}
)

documents = retriever.invoke(question)
```

可以把它们理解成：

```text
VectorStore：具体的向量数据库
Retriever：对外提供检索能力的接口
```

使用 Retriever 后，上层 RAG 不需要关心底层到底是 Chroma、Qdrant 还是其他向量库。

## 二、最小 Retriever

```python
retriever = vector_store.as_retriever(
    search_kwargs={
        "k": 2,
    },
)

documents = retriever.invoke(
    "RunnableParallel 是什么？"
)
```

这里 invoke 的输入是问题，输出是 Document 列表。

## 三、什么是 MMR

普通相似度检索可能返回两个内容很接近的文档：

```text
文档 A：RunnableParallel 的定义
文档 B：RunnableParallel 的另一个重复说明
```

MMR 试图在两个目标之间平衡：

```text
相关性：和问题相关
多样性：和已经选中的结果不要太重复
```

## 四、MMR 参数

本项目使用：

```python
retriever = vector_store.as_retriever(
    search_type="mmr",
    search_kwargs={
        "k": 2,
        "fetch_k": 6,
        "lambda_mult": 0.5,
    },
)
```

含义：

```text
fetch_k=6：
先找出 6 个候选文档

k=2：
最终返回 2 个文档

lambda_mult=0.5：
在相关性和多样性之间取平衡
```

可以把过程想象成：

```text
先找 6 个可能相关的文档
        ↓
逐个比较相关程度和重复程度
        ↓
选出 2 个更有价值的文档
```

## 五、MMR 不是额外的模型

MMR 通常是在向量检索结果上进行数学计算，不需要再下载一个模型。它主要解决“返回结果太相似”的问题。

## 六、把 Retriever 接入 RAG

```python
def build_retriever_rag_chain(model, retriever):
    def retrieve_context(question):
        documents = retriever.invoke(question)
        return format_documents(documents)

    return (
        RunnableParallel(
            context=RunnableLambda(retrieve_context),
            question=RunnablePassthrough(),
        )
        | build_rag_prompt()
        | model
        | StrOutputParser()
    )
```

这样链的输入仍然是问题，但内部会先调用 Retriever。

## 七、运行本课代码

```bash
uv run python main.py --step 12 \
  --question "RunnableParallel 和 RunnableLambda 有什么区别？"
```

重点观察：

```text
search_type
k
fetch_k
lambda_mult
```

## 八、下一步思考

Retriever 只根据语义选择文档，但有时还需要按业务字段过滤，例如：

```text
只搜索 Runnable 主题
只搜索初级资料
只搜索某个版本的文档
```

下一课会学习 Metadata 过滤和来源引用。

