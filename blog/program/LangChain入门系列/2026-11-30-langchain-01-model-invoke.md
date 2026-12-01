---
slug: /langchain/lesson-01-model-invoke
title: "LangChain入门: 01 第一个模型调用"
date: 2026-11-30
authors: peterlee
tags: [LangChain, AI, Python]
keywords: [LangChain入门, model.invoke, 大语言模型, Python]
description: "从零理解 LangChain，并完成第一个模型调用。"
---

这是一套写给初学者的 LangChain 入门教程。我们不会一上来就讲复杂的 Agent，而是从一行最基本的模型调用开始，逐步理解 Prompt、LCEL、LangGraph 和 RAG。

<!-- truncate -->

对应代码：[lesson_01_model_invoke.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_01_model_invoke.py)。

## 一、LangChain 是什么

大语言模型本身只负责“根据输入生成输出”。LangChain 做的事情，是把模型和 Prompt、输出解析器、历史记录、知识库、工具等能力连接起来。

可以把它理解成一套“组装 AI 应用的积木”：

```text
用户问题 → Prompt → 模型 → 解析结果 → 返回给用户
```

如果直接调用模型，你需要自己处理消息格式、历史对话和结果解析；使用 LangChain 后，这些步骤可以组合成一条清晰的链。

## 二、项目中的模型配置

本项目把模型创建集中在 `chat_model.py` 中：

```python
from langchain.chat_models import init_chat_model

from settings import get_settings


def create_model():
    setting = get_settings().model_setting
    return init_chat_model(
        model=setting.model_name,
        model_provider="deepseek",
        api_key=setting.model_key.get_secret_value(),
        base_url=setting.model_url,
    )
```

配置放在 `.env` 中，密钥不要直接写进 Python 文件：

```ini
DEEPSEEK_API_KEY=你的API_KEY
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat
DEEPSEEK_THINKING=disabled
```

这样做有两个好处：一是代码可以提交到 Git，二是更换模型时只需要修改配置。

## 三、调用 `invoke`

最简单的调用方式是：

```python
from chat_model import create_model

model = create_model()
response = model.invoke("请用一句话解释什么是 Python。")

print(response)
print(response.content)
```

`invoke` 的意思是“执行一次”。模型通常返回一个 `AIMessage`，而不是普通字符串：

```python
AIMessage(
    content="Python 是一种简单易学、用途广泛的编程语言。"
)
```

真正的文本在 `response.content` 中。

## 四、`invoke` 是哪个类的方法

在 LangChain 中，模型实现了 `Runnable` 接口。Runnable 提供统一的执行方法：

```python
model.invoke(input)    # 同步执行一次
model.batch(inputs)    # 批量执行
model.stream(input)    # 流式执行
model.ainvoke(input)   # 异步执行
```

后面我们会看到，Prompt 模板、输出解析器和组合后的链也都是 Runnable，所以它们都可以使用 `invoke`。

## 五、运行本课代码

在项目根目录执行：

```bash
uv run python main.py --step 1 \
  --question "请用一句话解释什么是 Python。"
```

如果看到模型返回的回答，说明最小调用闭环已经打通：

```text
问题 → 模型 → AIMessage → 文本
```

## 六、初学者常见问题

### 为什么不能直接 `print(response)`？

可以打印，但你看到的是消息对象的结构。应用展示给用户时，通常应该使用：

```python
print(response.content)
```

### 为什么 API Key 不能写死？

因为代码可能被提交到 GitHub、发送给别人或出现在日志里。密钥泄露后，别人可能使用你的账户产生费用。

### 模型为什么有时答错？

模型是根据概率生成文本，并不等于数据库。后续的 RAG 会让模型先读取外部资料，再根据资料回答。

## 七、本课小练习

把问题分别改成下面三种，观察回答差异：

```text
什么是 LangChain？
Python 和 JavaScript 有什么区别？
请给我一个简单的 Python 函数。
```

下一课我们会学习如何使用 `SystemMessage`、`HumanMessage` 和 `AIMessage` 更准确地表达对话角色。

