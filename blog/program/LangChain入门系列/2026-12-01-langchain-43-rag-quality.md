---
slug: /langchain/lesson-43-rag-quality
title: "LangChain入门: 43 评估生产级 RAG 的召回率和引用覆盖率"
date: 2026-12-01
authors: peterlee
tags: [LangChain, RAG, Agent, 评估, 检索质量]
keywords: [LangChain入门, RAG评估, Precision, Recall, F1, 引用覆盖率, 检索质量]
description: "使用标注数据评估 RAG 的 Precision、Recall、F1 和引用覆盖率，定位检索系统真正的问题。"
---

RAG 回答质量差时，不要只说“模型不够聪明”。

问题可能出在：

- 根本没有召回正确文档；
- 召回了太多无关文档；
- 模型没有使用检索结果；
- 回答引用了不存在的来源。

第 43 步把 RAG 拆成可测量的指标。

<!-- truncate -->

对应代码：[lesson_43_rag_quality.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_43_rag_quality.py)。

## 一、Precision 和 Recall

假设正确资料是 A，检索结果是 A、B、C。

```text
Precision = 正确召回数量 / 实际召回数量
          = 1 / 3

Recall = 正确召回数量 / 应该召回数量
       = 1 / 1
```

Precision 回答“召回结果里有多少有用”，Recall 回答“应该找出的资料找到了多少”。

## 二、F1

Precision 和 Recall 需要平衡：

```text
F1 = 2 × Precision × Recall / (Precision + Recall)
```

只追求 Recall，可能把大量噪声交给模型；只追求 Precision，可能漏掉关键资料。

## 三、准备标注样例

```python
@dataclass(frozen=True)
class RetrievalCase:
    question: str
    gold_sources: frozenset[str]
```

gold_sources 是人工标注的正确来源：

```python
RetrievalCase(
    "LangGraph 如何保存状态？",
    frozenset({"langgraph.md"}),
)
```

然后运行当前 Retriever，比较实际来源和 gold_sources。

## 四、引用覆盖率

检索质量还不够，回答也应该引用正确来源：

```python
def citation_coverage(citations, retrieved_sources):
    if not citations:
        return 0.0
    return len(
        set(citations) & retrieved_sources
    ) / len(set(citations))
```

这可以发现模型没有引用、引用了不存在的文档，或引用与当前问题无关。

## 五、本步小结

```text
检索评估：Precision / Recall / F1
回答评估：事实正确性 / 相关性
引用评估：来源存在 / 引用覆盖
系统评估：延迟 / 成本 / 错误率
```

这样才能知道问题到底在 Retriever、Prompt、模型还是数据集。

