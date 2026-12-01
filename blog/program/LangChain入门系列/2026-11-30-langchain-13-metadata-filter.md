---
slug: /langchain/lesson-13-metadata-filter
title: "LangChain入门: 13 Metadata 过滤与来源引用"
date: 2026-11-30
authors: peterlee
tags: [LangChain, RAG, Chroma, Python]
keywords: [LangChain入门, metadata, filter, 来源引用, Document]
description: "使用文档元数据过滤检索范围，并让回答可以追溯来源。"
---

向量相似度解决了“语义是否相关”，但业务应用通常还需要“只搜索哪一类资料”。本课学习 Metadata 过滤和来源引用。

<!-- truncate -->

对应代码：[lesson_13_metadata_filter.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_13_metadata_filter.py)。

## 一、什么是 Metadata

一个 Document 不只有正文：

```python
Document(
    page_content="RunnableParallel 会并行执行多个分支。",
    metadata={
        "source": "runnable.md",
        "topic": "runnable",
        "level": "beginner",
    },
)
```

page_content 是正文，metadata 是来源、主题、时间等附加属性。

常见元数据包括：

- source：来源文件
- topic：主题
- level：难度
- version：文档版本
- created_at：创建时间
- tenant_id：租户 ID

## 二、为什么需要 Metadata 过滤

假设知识库里有这些内容：

```text
LangChain 文档
Python 文档
JavaScript 文档
产品说明书
```

用户问题是：

```text
只搜索 LangChain 的初级资料
```

仅靠向量相似度不一定能保证结果全部符合这个条件。Metadata 可以先按结构化字段过滤：

```python
retriever = vector_store.as_retriever(
    search_kwargs={
        "k": 2,
        "filter": {
            "topic": "runnable",
        },
    },
)
```

这表示只搜索 topic 等于 runnable 的文档。

## 三、本项目中的元数据

```python
KNOWLEDGE_BASE = [
    Document(
        page_content=(
            "RunnableLambda 可以把普通 Python 函数包装成 Runnable。"
        ),
        metadata={
            "source": "runnable.md",
            "topic": "runnable",
            "level": "beginner",
        },
    ),
]
```

第 13 步会使用：

```python
filter={"topic": "runnable"}
```

因此 LangGraph 和结构化输出的资料不会进入这次检索。

## 四、元数据过滤和向量检索的区别

可以把两者分成两层：

```text
Metadata Filter：
满足结构化条件吗？

Embedding Similarity：
语义上相关吗？
```

例如：

```text
topic=runnable
        ↓
只留下 Runnable 文档
        ↓
在这些文档里进行向量相似度排序
```

## 五、来源引用

检索资料时保留来源：

```python
def format_documents_with_metadata(documents):
    return "\n\n".join(
        (
            f"[来源：{document.metadata.get('source', '未知')}]"
            f"[主题：{document.metadata.get('topic', '未知')}]"
            f"[难度：{document.metadata.get('level', '未知')}]\n"
            f"{document.page_content}"
        )
        for document in documents
    )
```

Prompt 还可以要求模型明确列出来源：

```python
(
    "system",
    "只能根据提供的资料回答。"
    "回答末尾必须列出使用的来源。",
)
```

最终输出：

```text
回答：RunnableParallel 会把一个输入交给多个分支。

来源：
- runnable.md
```

## 六、为什么不能完全相信模型生成的来源

Prompt 要求来源并不等于模型一定会诚实引用。更可靠的做法是：

1. 程序保存实际检索到的文档
2. 程序生成来源列表
3. 模型只负责生成正文
4. 前端展示程序确认过的来源

这样可以避免模型编造一个知识库中不存在的文件名。

## 七、运行本课代码

```bash
uv run python main.py --step 13 \
  --question "RunnableParallel 和 RunnableLambda 有什么区别？"
```

你会看到过滤条件、元数据和来源信息。

## 八、文档更新时要注意集合版本

旧 Chroma 集合可能没有新增加的 metadata。如果修改了文档结构，应该：

- 使用新的 collection_name
- 删除并重新索引
- 或实现增量更新和迁移

本项目第 13 步使用了独立集合：

```text
langchain_study_metadata
```

这是为了避免旧数据和新结构混在一起。

下一课会学习聊天历史如何参与 RAG。

