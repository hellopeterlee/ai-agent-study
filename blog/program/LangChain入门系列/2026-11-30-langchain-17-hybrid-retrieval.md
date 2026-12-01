---
slug: /langchain/lesson-17-hybrid-retrieval
title: "LangChain入门: 17 混合检索与 RRF 重排"
date: 2026-11-30
authors: peterlee
tags: [LangChain, RAG, Chroma, Python]
keywords: [LangChain入门, 混合检索, RRF, 关键词检索, 向量检索]
description: "组合关键词检索和向量检索，并使用 RRF 融合两路排名。"
---

关键词检索和向量检索各有优点。本课同时使用两种方式，再用 RRF 统一排名。

<!-- truncate -->

对应代码：[lesson_17_hybrid_retrieval.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_17_hybrid_retrieval.py)。

## 一、两种检索方式的特点

关键词检索擅长：

- 精确匹配类名
- 匹配错误代码
- 搜索版本号
- 找到明确出现的专有名词

向量检索擅长：

- 理解同义表达
- 找到语义相近的句子
- 处理自然语言提问
- 匹配不完全相同的说法

因此可以让两路检索互相补充。

## 二、混合检索流程

```text
问题
 ├──→ 关键词检索 ──→ 候选列表 A
 └──→ 向量检索 ───→ 候选列表 B
                         ↓
                    RRF 融合排名
                         ↓
                      Top K 文档
```

## 三、RRF 是什么

RRF 是 Reciprocal Rank Fusion，中文可以理解为“倒数排名融合”。

简化公式：

```text
RRF(doc) = Σ 1 / (k + rank)
```

如果一个文档在两路结果中都出现，它会得到两份分数，因此更容易排在前面。

项目中使用：

```python
scores[key] += 1 / (self.rrf_k + rank)
```

其中：

- rank 是文档在某一路结果中的排名
- rrf_k 是平滑参数
- key 用来识别同一个文档

## 四、实现混合 Retriever

```python
class HybridRetriever:
    def invoke(self, question: str) -> list[Document]:
        keyword_documents = retrieve_documents(
            question,
            limit=4,
        )
        vector_documents = self.vector_store.similarity_search(
            question,
            k=4,
        )

        return self.fuse_by_rrf(
            keyword_documents,
            vector_documents,
        )
```

只要对象有 invoke 方法，就可以接入前面学习的 RAG 链。

## 五、为什么需要去重

两路检索可能都返回同一个文档：

```text
关键词结果：runnable.md / RunnableParallel
向量结果：runnable.md / RunnableParallel
```

如果不去重，Prompt 中会重复出现相同内容，浪费上下文空间。

本项目使用 source 和 page_content 组合成文档键：

```python
key = (
    f"{document.metadata.get('source', '')}:"
    f"{document.page_content}"
)
```

## 六、运行本课代码

```bash
uv run python main.py --step 17 \
  --question "RunnableParallel 和 RunnableLambda 有什么区别？"
```

你会看到：

```text
关键词候选数
向量候选数
RRF 重排结果
RRF 分数
模型回答
```

## 七、RRF 和真正的 Reranker

RRF 只看“排名”，并不深入理解文档内容。

真正的 Reranker 会重新阅读：

```text
问题 + 候选文档
        ↓
判断这个文档到底有多相关
        ↓
返回新的排序
```

下一课会使用 LLM 完成真正的候选文档重排。

