---
slug: /langchain/lesson-36-grounded-rag
title: "LangChain入门: 36 给 RAG 回答增加引用和可信度校验"
date: 2026-12-01
authors: peterlee
tags: [LangChain, RAG, Agent, 可信度, 引用]
keywords: [LangChain入门, Grounded RAG, RAG引用, with_structured_output, 答案校验, 可信度]
description: "让 RAG 返回答案、引用来源和信心分数，并检查引用是否真的来自本次检索结果。"
---

前面的 RAG 已经可以检索资料并生成答案。

但是，“答案看起来合理”不代表它真的来自检索资料。

第 36 步增加三层约束：

- 让模型返回结构化答案；
- 要求模型返回引用来源；
- 程序检查引用是否真的存在于检索结果中。

<!-- truncate -->

对应代码：[lesson_36_grounded_rag.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_36_grounded_rag.py)。

## 一、RAG 的核心风险

一个 RAG 应用可能出现：

1. 检索到了资料，但模型没有使用；
2. 模型回答了资料中不存在的内容；
3. 模型生成了一个不存在的文件名作为引用；
4. 资料不足时仍然给出非常肯定的答案；
5. 用户无法知道答案来自哪里。

所以 RAG 不仅要问“答得像不像”，还要问：

```text
答案来自哪些资料？
这些资料真的被检索到了吗？
资料足够支持这个结论吗？
```

## 二、让模型返回结构化结果

定义一个 Pydantic 模型：

```python
class GroundedAnswer(BaseModel):
    answer: str
    citations: list[str] = Field(
        default_factory=list
    )
    confidence: float = Field(
        ge=0,
        le=1,
    )
```

调用：

```python
structured_model = model.with_structured_output(
    GroundedAnswer
)

answer = (
    prompt
    | structured_model
).invoke(
    {
        "context": context,
        "question": question,
    }
)
```

此时得到的不是一段随意字符串，而是一个有字段和类型约束的对象。

## 三、引用来源必须来自检索结果

检索结果可能包含：

```text
runnable.md
langgraph.md
```

程序可以建立允许引用的集合：

```python
available_sources = {
    document.metadata["source"]
    for document in documents
}
```

然后检查模型返回的 citations：

```python
unknown_sources = (
    set(answer.citations)
    - available_sources
)

if unknown_sources:
    print("发现不存在的引用")
```

这一步不能证明答案百分之百正确，但可以阻止最明显的伪引用。

## 四、信心分数应该如何理解

本课的 confidence 是模型给出的自评，不是数学意义上的概率。

它可以作为提示信号：

- 0.9：模型认为资料比较充分；
- 0.5：资料可能不完整；
- 0.2：应该谨慎回答或请求补充资料。

不要因为模型输出了 0.95，就把它当成事实正确率。生产系统还应该结合：

- 检索分数；
- 引用覆盖率；
- 规则校验；
- 评估集；
- 人工抽查。

## 五、资料不足时应该拒答

一个可靠的 RAG Prompt 应该明确要求：

```text
只能根据资料回答。
资料不足时明确说不知道。
不要使用资料之外的常识补充。
```

如果模型发现资料只提到 LangGraph 使用节点和边，但没有解释每个节点的详细职责，就应该说明资料不足，而不是凭空扩展。

这是一种“有依据地回答”，比“任何问题都给出完整答案”更可靠。

## 六、本步小结

```text
检索资料
  ↓
结构化答案
  ↓
引用来源
  ↓
程序校验引用
  ↓
根据可信度决定是否回答
```

RAG 的目标不是让模型永远回答，而是让答案可以追溯、可以检查、可以在证据不足时停止。

