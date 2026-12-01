---
slug: /langchain/lesson-07-structured-output
title: "LangChain入门: 07 结构化输出与 Pydantic"
date: 2026-11-30
authors: peterlee
tags: [LangChain, AI, Python]
keywords: [LangChain入门, structured output, Pydantic, with_structured_output]
description: "让模型返回可校验、可直接被程序使用的结构化对象。"
---

模型返回自然语言很适合聊天，但不适合程序直接处理。例如我们希望模型返回标题、摘要、关键词和难度，就不应该依赖字符串解析。本课学习结构化输出。

<!-- truncate -->

对应代码：[lesson_07_structured_output.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_07_structured_output.py)。

## 一、自然语言输出的问题

普通回答可能是：

```text
标题：RunnableParallel
摘要：它可以并行执行多个 Runnable。
关键词：并行、Runnable、LCEL
难度：2
```

看起来有规律，但仍然可能出现：

- 字段名称变化
- 难度写成“简单”
- 关键词没有列表格式
- 多出解释文字
- JSON 少逗号导致解析失败

结构化输出的目标是让模型返回一个符合规则的对象。

## 二、定义 Pydantic 模型

本项目的学习笔记模型：

```python
from pydantic import BaseModel, Field


class StudyNote(BaseModel):
    title: str = Field(description="学习主题的简短标题")
    summary: str = Field(description="用一两句话概括主题")
    keywords: list[str] = Field(description="主题关键词列表")
    difficulty: int = Field(
        ge=1,
        le=5,
        description="学习难度，只能是 1 到 5",
    )
```

这里的字段就是模型需要返回的结构：

```text
title      → 字符串
summary    → 字符串
keywords   → 字符串列表
difficulty → 1 到 5 的整数
```

## 三、调用 with_structured_output

```python
from chat_model import create_model

model = create_model()
structured_model = model.with_structured_output(StudyNote)

note = structured_model.invoke(
    "请整理一份 RunnableParallel 的学习笔记。"
)

print(note.title)
print(note.summary)
print(note.keywords)
print(note.difficulty)
```

返回值不再只是文本，而是一个 StudyNote 对象。

## 四、字段名为什么很重要

模型需要知道：

```python
difficulty: int
```

代表学习难度，而不是文章编号。

字段名有业务意义时，模型更容易正确填充：

```text
title
summary
keywords
difficulty
```

比下面这种名字清晰：

```python
field_a
field_b
value_1
value_2
```

description 也很重要，但它主要是对字段的补充说明。通常可以这样理解：

```text
字段名：告诉模型“这个字段是什么”
description：进一步告诉模型“应该怎样填写”
类型：限制数据格式
校验规则：限制数据范围
```

## 五、Field 的校验作用

```python
difficulty: int = Field(ge=1, le=5)
```

表示：

```text
必须是整数
最小值是 1
最大值是 5
```

如果模型返回 8，Pydantic 校验就会失败，而不是让错误数据继续进入业务代码。

## 六、保存为 JSON

```python
print(note.model_dump_json(indent=2, ensure_ascii=False))
```

输出类似：

```json
{
  "title": "RunnableParallel",
  "summary": "RunnableParallel 可以把一个输入交给多个 Runnable 分支。",
  "keywords": ["Runnable", "并行", "LCEL"],
  "difficulty": 2
}
```

这类数据可以直接保存到数据库、发送给前端或交给后续函数处理。

## 七、运行本课代码

```bash
uv run python main.py --step 7 \
  --question "请整理 RunnableParallel 的学习笔记。"
```

## 八、自然语言和结构化输出如何选择

适合普通文本：

```python
model.invoke("请介绍一下 LangChain。")
```

适合结构化数据：

```python
model.with_structured_output(StudyNote)
```

可以把它们理解成：

```text
聊天回答 → 给人阅读
结构化输出 → 给程序处理
```

## 九、本课小练习

定义一个简历结构：

```python
class ResumeProfile(BaseModel):
    name: str
    skills: list[str]
    years_of_experience: int
```

然后让模型从一段自我介绍中提取结构化信息。

下一课我们会学习 LangGraph，以及如何保存多轮对话。

