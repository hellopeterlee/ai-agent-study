---
slug: /langchain/lesson-11-document-chunks
title: "LangChain入门: 11 文档切分与 Chunk 检索"
date: 2026-11-30
authors: peterlee
tags: [LangChain, RAG, Embedding, Python]
keywords: [LangChain入门, Document, Chunk, RecursiveCharacterTextSplitter, 文档切分]
description: "理解为什么要切分文档，以及 chunk_size 和 chunk_overlap 的作用。"
---

真实知识库里的文档通常很长，不能把整篇文章一次性当成一个检索单元。本课学习文档切分。

<!-- truncate -->

对应代码：[lesson_11_document_chunks.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_11_document_chunks.py)。

## 一、为什么要切分文档

如果一篇文档包含几十页内容，整篇文档只有一个向量，会产生两个问题：

1. 搜索粒度太粗
2. 返回的上下文包含大量无关内容

更好的方式是：

```text
一篇长文档
   ↓
多个小 Chunk
   ↓
每个 Chunk 单独生成向量
   ↓
检索最相关的 Chunk
```

## 二、使用文本切分器

```python
from langchain_text_splitters import (
    RecursiveCharacterTextSplitter,
)

splitter = RecursiveCharacterTextSplitter(
    chunk_size=45,
    chunk_overlap=8,
    separators=["\n\n", "\n", "。", "，", " ", ""],
    add_start_index=True,
)

chunks = splitter.split_documents(KNOWLEDGE_BASE)
```

## 三、chunk_size

```python
chunk_size=45
```

表示每个 Chunk 的目标大小。项目中使用较小的值，是为了让示例输出清晰。

生产项目不能盲目照抄 45，需要结合：

- 文档语言
- 模型上下文长度
- 内容结构
- 查询问题长度
- 每次希望返回多少资料

如果 Chunk 太小：

```text
上下文不完整，语义容易被切断
```

如果 Chunk 太大：

```text
检索不够精确，Prompt 变得很长
```

## 四、chunk_overlap

```python
chunk_overlap=8
```

表示相邻 Chunk 之间保留 8 个字符的重叠。

例如：

```text
Chunk 1：LangGraph 使用 StateGraph、节点和边...
Chunk 2：...节点和边编排有状态工作流
```

重叠可以减少一句话被切成两半后丢失上下文的问题。

## 五、元数据会被保留

原文档的来源信息会继续存在：

```python
Document(
    page_content="...",
    metadata={
        "source": "langgraph.md",
        "start_index": 20,
    },
)
```

这样回答时可以告诉用户资料来自哪个文件。

## 六、Chunk 不是越小越好

切分的目标不是把文本切得越碎越好，而是让每个 Chunk 尽量满足：

```text
内容相对完整
主题相对集中
长度适合检索
能够独立解释一部分知识
```

代码文档、Markdown 标题、表格和列表通常还需要更有针对性的切分策略。

## 七、运行本课代码

```bash
uv run python main.py --step 11 \
  --question "LangGraph 中的 MessagesState 有什么作用？"
```

你会看到原始文档数、切分后的 Chunk 数以及检索到的 Chunk。

## 八、常见问题

### 文档更新后为什么检索结果没变？

因为 Chroma 中已经有旧向量。学习项目中可以删除：

```text
data/chroma/
```

然后重新运行索引。

生产项目应该实现文档版本、增量更新和旧文档删除，而不是简单删除整个数据库。

下一课会学习 Retriever 和 MMR。

