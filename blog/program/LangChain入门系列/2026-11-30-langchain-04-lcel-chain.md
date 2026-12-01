---
slug: /langchain/lesson-04-lcel-chain
title: "LangChain入门: 04 LCEL 链式调用"
date: 2026-11-30
authors: peterlee
tags: [LangChain, AI, Python]
keywords: [LangChain入门, LCEL, RunnableSequence, 管道]
description: "理解 LangChain 表达式语言 LCEL，并组装第一条处理链。"
---

上一课的 Prompt 模板已经可以生成消息。本课继续把 Prompt、模型和输出解析器连接起来，形成一条完整的 LCEL 链。

<!-- truncate -->

对应代码：[lesson_04_lcel_chain.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_04_lcel_chain.py)。

## 一、什么是 LCEL

LCEL 是 LangChain Expression Language，也就是 LangChain 表达式语言。它允许我们使用 `|` 把多个 Runnable 连接起来：

```python
chain = prompt | model | parser
```

这和 Linux 管道有点像：前一个步骤的输出，会成为后一个步骤的输入。

```text
输入字典
   ↓
Prompt 模板
   ↓
消息列表
   ↓
聊天模型
   ↓
AIMessage
   ↓
输出解析器
   ↓
字符串
```

## 二、最小 LCEL 链

```python
from langchain_core.output_parsers import StrOutputParser

from chat_model import create_model
from prompts import build_prompt

model = create_model()
chain = build_prompt() | model | StrOutputParser()

answer = chain.invoke(
    {
        "role": "LangChain 入门老师",
        "question": "LCEL 是什么？",
    }
)

print(answer)
```

## 三、每个步骤分别做什么

### 第一步：Prompt 模板

```python
build_prompt()
```

输入是字典，输出是消息列表。

### 第二步：模型

```python
model
```

输入是消息列表，输出通常是 `AIMessage`。

### 第三步：解析器

```python
StrOutputParser()
```

输入是 `AIMessage`，输出是普通字符串。

## 四、`RunnableSequence`

当我们写下：

```python
prompt | model | parser
```

LangChain 会创建一个顺序执行的 Runnable，通常可以理解为 `RunnableSequence`。

实际开发中更推荐使用 `|`，因为更短，也更容易看懂数据流向。

## 五、`invoke` 作用在哪个对象上

```python
chain.invoke(data)
```

这里的 `chain` 不是模型，而是整个组合后的 Runnable。调用它时，LangChain 会自动按顺序执行所有步骤。

它等价于：

```python
messages = prompt.invoke(data)
response = model.invoke(messages)
answer = parser.invoke(response)
```

## 六、常见错误

### 1. 忘记提供模板变量

如果模板需要：

```python
{role}
{question}
```

调用时就必须传入：

```python
{
    "role": "Python 老师",
    "question": "什么是列表？",
}
```

### 2. 把解析器放在模型前面

错误：

```python
prompt | StrOutputParser() | model
```

解析器需要处理模型输出，所以通常应该放在模型之后：

```python
prompt | model | StrOutputParser()
```

## 七、运行本课代码

```bash
uv run python main.py --step 4 \
  --question "请用例子解释 LCEL。"
```

本课最重要的记忆点是：

```text
LCEL = 用 Runnable 组合数据处理流程
```

下一课我们会把普通的一次性输出改成流式输出。

