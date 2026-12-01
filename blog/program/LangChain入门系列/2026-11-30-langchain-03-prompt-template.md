---
slug: /langchain/lesson-03-prompt-template
title: "LangChain入门: 03 Prompt 模板与变量"
date: 2026-11-30
authors: peterlee
tags: [LangChain, AI, Python]
keywords: [LangChain入门, PromptTemplate, ChatPromptTemplate, 提示词模板]
description: "使用 ChatPromptTemplate 管理固定提示词和动态变量。"
---

当应用只有一个问题时，直接写字符串没有问题。但只要多个地方需要使用相同的提示词，就应该把“固定规则”和“动态数据”分开。本课学习 Prompt 模板。

<!-- truncate -->

对应代码：[lesson_03_prompt_template.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_03_prompt_template.py)。

## 一、什么是 Prompt 模板

普通字符串：

```python
question = "什么是 Python？"
prompt = f"你是一位老师，请回答：{question}"
```

Prompt 模板：

```python
from langchain_core.prompts import ChatPromptTemplate

prompt = ChatPromptTemplate.from_messages(
    [
        ("system", "你是一位{role}，回答要简洁，并给出一个具体例子。"),
        ("human", "请回答这个问题：{question}"),
    ]
)
```

`{role}` 和 `{question}` 是变量，调用时再传入具体值。

## 二、格式化模板

```python
messages = prompt.format_messages(
    role="LangChain 入门老师",
    question="什么是 Runnable？",
)

print(messages)
```

生成的消息大致是：

```text
SystemMessage: 你是一位 LangChain 入门老师，回答要简洁，并给出一个具体例子。
HumanMessage: 请回答这个问题：什么是 Runnable？
```

然后可以把消息交给模型：

```python
response = model.invoke(messages)
print(response.content)
```

## 三、模板也可以直接组成链

在 LangChain 中，Prompt 模板本身是 Runnable，因此可以写成：

```python
chain = prompt | model
response = chain.invoke(
    {
        "role": "LangChain 入门老师",
        "question": "什么是 Runnable？",
    }
)
```

这里的字典会被模板使用，模板生成消息后，再把消息交给模型。

## 四、为什么不要把用户输入直接拼进系统规则

不推荐：

```python
prompt = f"你是一位老师。用户说：{user_input}"
```

更清晰的方式是：

```python
prompt = ChatPromptTemplate.from_messages(
    [
        ("system", "你是一位老师。"),
        ("human", "用户问题：{question}"),
    ]
)
```

这样可以明确区分系统规则和用户内容，也更容易复用和测试。

## 五、变量名称为什么重要

模板中的变量名必须和调用时的字典键对应：

```python
("human", "请回答：{question}")
```

调用时必须提供：

```python
{"question": "什么是 LangChain？"}
```

如果写成：

```python
{"query": "什么是 LangChain？"}
```

就会因为缺少 `question` 变量而报错。

## 六、运行本课代码

```bash
uv run python main.py --step 3 \
  --question "请解释 Prompt 模板的作用。"
```

本项目的模板集中在：

```text
prompts.py
```

集中管理的好处是：修改一处，所有使用这个模板的链都会使用新规则。

## 七、本课小练习

给模板增加一个变量：

```python
("system", "你是一位{role}，使用{language}回答。")
```

然后这样调用：

```python
{
    "role": "Python 老师",
    "language": "中文",
}
```

下一课会把 Prompt、模型和输出解析器连接成完整的 LCEL 链。

