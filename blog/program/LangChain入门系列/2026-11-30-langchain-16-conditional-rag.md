---
slug: /langchain/lesson-16-conditional-rag
title: "LangChain入门: 16 条件分支与 RAG 兜底"
date: 2026-11-30
authors: peterlee
tags: [LangChain, LangGraph, RAG, AI]
keywords: [LangChain入门, 条件边, fallback, 结构化输出, 资料评估]
description: "让 LangGraph 根据资料相关性选择回答分支或安全兜底分支。"
---

一个可靠的 RAG 不能只会“找到资料然后回答”，还应该知道资料是否真的能回答问题。本课使用 LangGraph 条件边实现安全兜底。

<!-- truncate -->

对应代码：[lesson_16_conditional_rag.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_16_conditional_rag.py)。

## 一、为什么需要兜底

如果知识库只有 LangChain 内容，用户却问：

```text
请介绍量子纠缠的实验发展史。
```

向量库仍然可能返回“最接近”的 LangChain 文档。如果直接把这些文档交给模型，模型可能胡乱关联。

更安全的流程是：

```text
检索
  ↓
判断资料是否相关
  ├── 是 → 回答
  └── 否 → 明确说资料不足
```

## 二、用 Pydantic 表示判断结果

```python
class RetrievalGrade(BaseModel):
    relevant: bool = Field(
        description="资料是否足以回答当前问题"
    )
    reason: str = Field(
        description="做出判断的简短理由"
    )
```

模型必须返回：

```json
{
  "relevant": true,
  "reason": "资料直接解释了 RunnableParallel。"
}
```

这是第 7 课结构化输出的实际应用。

## 三、定义条件图状态

```python
class ConditionalRAGState(TypedDict, total=False):
    question: str
    documents: list[Document]
    context: str
    relevant: bool
    grade_reason: str
    answer: str
```

relevant 字段决定下一步走哪条路径。

## 四、添加条件边

```python
def route_after_grade(state):
    return "answer" if state.get("relevant", False) else "fallback"


graph.add_conditional_edges(
    "grade_context",
    route_after_grade,
    {
        "answer": "answer",
        "fallback": "fallback",
    },
)
```

如果 route_after_grade 返回 answer，进入回答节点；返回 fallback，进入兜底节点。

## 五、兜底节点

```python
def fallback(state):
    return {
        "answer": (
            "资料不足，我无法基于当前知识库可靠回答这个问题。"
        )
    }
```

这比让模型随便猜更可靠。

## 六、完整工作流

```text
START
  ↓
retrieve
  ↓
grade_context
  ├── relevant=True  → answer → END
  └── relevant=False → fallback → END
```

## 七、运行本课代码

```bash
uv run python main.py --step 16 \
  --question "RunnableParallel 是什么？"
```

程序会同时演示两个问题：

1. RunnableParallel：应该进入 answer 分支
2. 量子纠缠实验发展史：应该进入 fallback 分支

## 八、兜底不是简单的关键词判断

最简单的兜底可以检查：

```python
if not documents:
    return fallback
```

但向量库有时总会返回“最接近”的文档，所以本项目还让模型判断资料内容是否真正相关。

生产项目中还可以结合：

- 相似度分数阈值
- 专门的分类模型
- 人工标注数据
- 多次评估结果

下一课会把关键词检索和向量检索组合起来。

