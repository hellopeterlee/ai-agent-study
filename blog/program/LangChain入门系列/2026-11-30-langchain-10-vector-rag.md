---
slug: /langchain/lesson-10-vector-rag
title: "LangChain入门: 10 真正的 Embedding 与向量检索"
date: 2026-11-30
authors: peterlee
tags: [LangChain, RAG, Embedding, Chroma]
keywords: [LangChain入门, Embedding, 向量数据库, 千帆, Chroma]
description: "使用千帆在线 Embedding 和 Chroma 完成真正的语义检索。"
---

关键词检索只能比较“字面有没有出现”。本课使用真正的 Embedding，把文本转换成向量，再进行语义相似度检索。

<!-- truncate -->

对应代码：[lesson_10_vector_rag.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_10_vector_rag.py)。

## 一、Embedding 是什么

Embedding 会把文本转换成一串数字：

```text
"RunnableParallel 是什么？"
        ↓
[0.12, -0.08, 0.43, ...]
```

这串数字叫向量。

语义相近的文本，向量通常更接近：

```text
RunnableParallel 是什么？
如何并行运行多个 Runnable？
```

而语义差异较大的文本，向量距离会更远。

## 二、文档向量和查询向量

建立知识库时，把每篇文档转换成向量：

```text
文档 1 → 向量 1
文档 2 → 向量 2
文档 3 → 向量 3
```

查询时，再把用户问题转换成向量：

```text
用户问题 → 查询向量
```

然后比较查询向量和文档向量的距离。

非常重要：

> 文档和查询必须使用同一个 Embedding 模型，否则不在同一个向量空间中。

## 三、本项目使用千帆在线 Embedding

本项目不在本地下载模型，而是通过千帆 API 生成向量：

```python
class QianfanEmbeddings(Embeddings):
    def embed_documents(self, texts):
        return self._embed_batch(texts)

    def embed_query(self, text):
        return self._embed_batch([text])[0]
```

核心请求：

```python
response = httpx.post(
    f"{self.base_url}/embeddings",
    headers={
        "Authorization": f"Bearer {self.api_key}",
        "Content-Type": "application/json",
    },
    json={
        "model": self.model,
        "input": texts,
    },
)
```

配置：

```ini
QIANFAN_API_KEY=你的千帆API_KEY
QIANFAN_BASE_URL=https://qianfan.baidubce.com/v2
QIANFAN_EMBEDDING_MODEL=embedding-v1
```

API Key 必须是真实值，不能把“你的千帆API_KEY”这类中文说明直接填进去。

## 四、Chroma 做什么

```python
from langchain_chroma import Chroma

store = Chroma(
    collection_name="langchain_study_documents",
    embedding_function=create_embeddings(),
    persist_directory="data/chroma",
)
```

Chroma 负责：

- 保存文档
- 保存文档向量
- 接收查询向量
- 查找相似文档
- 持久化数据

当前项目的组合是：

```text
Embedding：千帆在线 API
向量库：本地 Chroma
```

模型不下载到本地，但 Chroma 数据会保存到：

```text
data/chroma/
```

## 五、添加和查询文档

```python
store.add_documents(KNOWLEDGE_BASE)

documents = store.similarity_search(
    "RunnableParallel 和 RunnableLambda 有什么区别？",
    k=2,
)
```

k=2 表示返回最相关的两个文档。

## 六、文档向量只生成一次

本项目会先检查集合是否已有数据：

```python
if not store.get(limit=1).get("ids"):
    store.add_documents(source_documents)
```

这样程序重启时不会重复生成全部文档向量。

但每次查询仍然需要把用户问题发送给千帆，生成查询向量。

## 七、运行本课代码

```bash
uv run python main.py --step 10 \
  --question "RunnableParallel 和 RunnableLambda 有什么区别？"
```

终端会显示：

```text
向量维度: ...
检索到的资料：
...
模型回答: ...
```

向量维度由 Embedding 模型决定，不要在业务逻辑里随意写死。

## 八、Embedding 不是答案

Embedding 只负责判断文本之间的语义接近程度：

```text
问题 → 向量
资料 → 向量
向量比较 → 找资料
```

真正组织语言、解释资料的仍然是聊天模型。

下一课会学习为什么长文档需要切成更小的 Chunk。

