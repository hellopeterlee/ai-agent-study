---
slug: /langchain/lesson-06-parallel-runnables
title: "LangChain入门: 06 RunnableParallel 与 RunnableLambda"
date: 2026-11-30
authors: peterlee
tags: [LangChain, AI, Python]
keywords: [LangChain入门, RunnableParallel, RunnableLambda, RunnablePassthrough, LCEL]
description: "用通俗例子理解 RunnableParallel、RunnableLambda 和 RunnablePassthrough。"
---

本课学习 LCEL 中非常重要的三个 Runnable：`RunnableParallel`、`RunnableLambda` 和 `RunnablePassthrough`。

<!-- truncate -->

对应代码：[lesson_06_parallel_runnables.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_06_parallel_runnables.py)。

## 一、先理解 Runnable

Runnable 可以简单理解为“可以被 LangChain 统一调用的对象”。只要对象符合 Runnable 的接口，就可以使用：

```python
invoke()
stream()
batch()
```

普通 Python 函数不是 Runnable，但可以用 `RunnableLambda` 包装。

## 二、RunnableLambda

```python
from langchain_core.runnables import RunnableLambda


def clean_question(question: str) -> str:
    return question.strip()


cleaner = RunnableLambda(clean_question)
result = cleaner.invoke("  什么是 LangChain？  ")
print(result)
```

执行结果：

```text
什么是 LangChain？
```

它的作用是把普通 Python 函数接入 LangChain 的 Runnable 管道。

也可以使用 lambda：

```python
length = RunnableLambda(lambda text: len(text))
print(length.invoke("LangChain"))
```

## 三、RunnablePassthrough

`RunnablePassthrough` 表示“输入什么，就原样传递什么”：

```python
from langchain_core.runnables import RunnablePassthrough

chain = RunnablePassthrough()
print(chain.invoke("hello"))
```

输出仍然是：

```text
hello
```

## 四、RunnableParallel

```python
from langchain_core.runnables import (
    RunnableLambda,
    RunnableParallel,
    RunnablePassthrough,
)

chain = RunnableParallel(
    original=RunnablePassthrough(),
    normalized=RunnableLambda(lambda text: text.strip()),
    length=RunnableLambda(len),
)

result = chain.invoke("  hello  ")
print(result)
```

结果类似：

```python
{
    "original": "  hello  ",
    "normalized": "hello",
    "length": 9,
}
```

一个输入同时进入三个分支，最终得到一个字典。

## 五、在 RAG 中的作用

RAG 需要同时准备两个字段：

```python
{
    "context": "检索到的资料",
    "question": "用户问题",
}
```

因此可以写成：

```python
chain = RunnableParallel(
    context=RunnableLambda(retrieve_context),
    question=RunnablePassthrough(),
)
```

这里：

```text
context 分支：问题 → 检索 → 资料
question 分支：问题 → 原样保留
```

这正好满足 Prompt 模板的两个变量。

## 六、运行本课代码

```bash
uv run python main.py --step 6 \
  --question "请解释 RunnableParallel。"
```

你会看到原始问题、清理后的问题、问题长度和模型回答同时出现在结果中。

## 七、常见误区

### Parallel 是多线程吗？

不一定。RunnableParallel 表示多个 Runnable 分支并行处理同一个输入，具体调度方式由 LangChain 执行器负责，不应该简单等同于你手写的 Python 多线程。

### RunnableLambda 只能处理字符串吗？

不是。它可以接收和返回任意适合后续步骤的数据：字符串、字典、列表或自定义对象。

下一课我们会让模型按照 Pydantic 模型返回结构化结果。

