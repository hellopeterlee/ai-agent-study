---
slug: /langchain/lesson-02-messages
title: "LangChain入门: 02 用 Message 表达对话角色"
date: 2026-11-30
authors: peterlee
tags: [LangChain, AI, Python]
keywords: [LangChain入门, SystemMessage, HumanMessage, AIMessage, 消息]
description: "理解 LangChain 中的消息类型和 system、human、assistant 角色。"
---

上一课我们直接把字符串交给模型。这种方式简单，但模型不知道哪些内容是系统规则，哪些内容是用户问题。本课学习 Message，让对话结构更清晰。

<!-- truncate -->

对应代码：[lesson_02_messages.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_02_messages.py)。

## 一、为什么要区分消息角色

下面两句话的作用完全不同：

```text
你是一位 Python 老师。
请解释列表推导式。
```

第一句是在规定模型的行为，第二句是用户真正的问题。如果把它们混成一段文本，模型仍然可能理解，但表达不够明确。

LangChain 用不同的消息类型表达不同角色：

```text
SystemMessage：系统规则和身份
HumanMessage：用户输入
AIMessage：模型历史回答
```

## 二、最基本的消息调用

```python
from langchain_core.messages import HumanMessage, SystemMessage

from chat_model import create_model

model = create_model()
messages = [
    SystemMessage(
        content="你是一位耐心的 Python 老师，请用初学者能听懂的方式回答。"
    ),
    HumanMessage(content="什么是列表推导式？"),
]

response = model.invoke(messages)
print(response.content)
```

传给模型的不是一个字符串，而是一个消息列表。模型可以根据角色理解每条消息的用途。

## 三、`SystemMessage` 的作用

```python
SystemMessage(
    content="你是一位 LangChain 老师，回答时必须给出一个代码例子。"
)
```

它适合放置稳定规则，例如：

- 你是谁
- 使用什么语言回答
- 回答应该详细还是简洁
- 是否必须给出例子
- 哪些内容不能编造

系统消息不是绝对安全边界，但通常会比普通用户文本更适合放置应用规则。

## 四、`HumanMessage` 和 `AIMessage`

多轮对话可以这样表示：

```python
from langchain_core.messages import AIMessage, HumanMessage

messages = [
    HumanMessage(content="RunnableParallel 是什么？"),
    AIMessage(content="它可以把同一个输入交给多个 Runnable 分支。"),
    HumanMessage(content="它和 RunnableLambda 有什么区别？"),
]
```

最后一句中的“它”需要结合前面的历史消息才能理解。后面学习对话历史和历史感知 RAG 时，就会频繁使用这种结构。

## 五、字符串和 Message 的区别

下面的调用适合快速测试：

```python
model.invoke("什么是 Python？")
```

下面的调用适合正式应用：

```python
model.invoke(
    [
        SystemMessage(content="你是一位 Python 老师。"),
        HumanMessage(content="什么是 Python？"),
    ]
)
```

可以把字符串理解为“只有一条用户消息”，而消息列表可以完整表达一段对话。

## 六、运行本课代码

```bash
uv run python main.py --step 2 \
  --question "请解释 Python 中的列表推导式。"
```

本项目的第 2 步代码位于：

```text
lessons/lesson_02_messages.py
```

## 七、初学者常见问题

### `AIMessage` 需要我们手动创建吗？

如果是模型的真实回答，通常由模型返回。只有在手动构造历史记录或编写测试时，才会自己创建 `AIMessage`。

### 消息顺序重要吗？

重要。对话历史一般按时间顺序排列：用户问题、模型回答、用户追问、模型回答。

### 系统消息能不能放在最后？

技术上可以组成消息列表，但通常把系统规则放在最前面，更符合常见模型接口的使用方式。

## 八、本课小练习

修改系统消息，让模型扮演不同角色：

```python
SystemMessage(content="你是一位严格的代码审查员。")
SystemMessage(content="你是一位喜欢举生活例子的老师。")
SystemMessage(content="你是一位只使用 Markdown 的技术作者。")
```

下一课我们会把固定消息和动态问题分开，学习 Prompt 模板。

