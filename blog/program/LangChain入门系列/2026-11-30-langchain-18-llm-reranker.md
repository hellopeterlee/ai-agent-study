---
slug: /langchain/lesson-18-llm-reranker
title: "LangChain入门: 18 使用 LLM 重排候选文档"
date: 2026-11-30
authors: peterlee
tags: [LangChain, RAG, AI, Python]
keywords: [LangChain入门, LLM Reranker, 重排, 候选文档, Top K]
description: "让模型重新判断候选文档的相关性，只把最有价值的资料交给回答链。"
---

混合检索负责“尽量召回可能相关的资料”，但召回结果中仍然可能有无关内容。本课使用 LLM Reranker 对候选文档重新排序。

<!-- truncate -->

对应代码：[lesson_18_llm_reranker.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_18_llm_reranker.py)。

## 一、召回和重排不是一回事

检索系统通常分成两层：

```text
召回 Recall：
从大量文档中找出一批候选

重排 Rerank：
对候选文档重新精细排序
```

例如：

```text
10000 篇文档
   ↓ 召回
20 篇候选文档
   ↓ 重排
2 篇最终文档
```

召回阶段追求速度和覆盖率，重排阶段追求准确率。

## 二、为什么使用 LLM 重排

混合检索可能返回：

```text
RunnableParallel
RunnableLambda
结构化输出
LangGraph
```

用户问的是：

```text
RunnableParallel 和 RunnableLambda 有什么区别？
```

LLM 可以阅读问题和候选资料，判断前两篇更相关，然后返回排序：

```text
[1, 0, 2, 3]
```

## 三、让模型返回文档编号

```python
class RerankResult(BaseModel):
    ranked_indexes: list[int] = Field(
        description="候选文档编号，按相关性从高到低排列"
    )
    reason: str = Field(
        description="排序依据的简短说明"
    )
```

候选文档会编号：

```text
[0] RunnableLambda 的说明
[1] RunnableParallel 的说明
[2] 结构化输出的说明
[3] LangGraph 的说明
```

模型只需要返回编号排序，而不是复制整篇文档。

## 四、重排链

```python
rerank_chain = (
    build_rerank_prompt()
    | model.with_structured_output(RerankResult)
)

result = rerank_chain.invoke(
    {
        "question": question,
        "candidates": candidate_text,
    }
)
```

返回：

```python
RerankResult(
    ranked_indexes=[1, 0, 2, 3],
    reason="前两篇直接回答了问题",
)
```

## 五、为什么还要清洗模型结果

模型可能返回：

```python
[1, 1, 99, 0]
```

这里有重复编号，也有超出候选范围的编号。程序不能盲目信任模型输出，因此需要清洗：

```python
def reorder_documents(documents, ranked_indexes, top_k=2):
    selected = []
    seen_indexes = set()

    for index in ranked_indexes:
        if index in seen_indexes:
            continue
        if not 0 <= index < len(documents):
            continue

        selected.append(documents[index])
        seen_indexes.add(index)

        if len(selected) == top_k:
            return selected

    return selected
```

这是一个重要的工程原则：

> 模型输出需要校验，不能直接当成程序事实。

## 六、最终回答

重排之后只把 Top K 放进回答 Prompt：

```python
answer = answer_chain.invoke(
    {
        "context": format_documents(reranked_documents),
        "question": question,
    }
)
```

这样可以减少无关上下文，降低模型混淆和 Token 消耗。

## 七、运行本课代码

```bash
uv run python main.py --step 18 \
  --question "RunnableParallel 和 RunnableLambda 有什么区别？"
```

程序会依次打印：

1. 候选文档
2. 模型返回的排序
3. 排序理由
4. 重排后的资料
5. 最终回答

## 八、LLM Reranker 的优缺点

优点：

- 不需要本地下载专用模型
- 可以直接使用已有聊天模型
- 规则容易理解和调整

缺点：

- 增加一次模型调用
- 增加响应延迟和费用
- 模型评分不一定稳定
- 候选文档过多时 Prompt 会变长

生产项目可以进一步学习专门的 Cross-Encoder Reranker、缓存、批量评分和离线评估。

至此，你已经完成了从模型调用、LCEL、LangGraph 到完整 RAG 的一套入门路线。

