---
slug: /langchain/lesson-46-langsmith-dataset
title: "LangChain入门: 46 使用 LangSmith 数据集做持续评估"
date: 2026-12-01
authors: peterlee
tags: [LangChain, LangSmith, Agent, 评估, 数据集]
keywords: [LangChain入门, LangSmith Dataset, Client, 离线评估, 在线评估, 回归测试]
description: "把固定问题集整理成 LangSmith Dataset，连接本地回归评估和线上追踪，持续观察 Agent 质量。"
---

第 34 步我们在本地使用固定样例做离线评估。

第 46 步进一步把这些样例整理成数据集，并预留 LangSmith SDK 接入。

<!-- truncate -->

对应代码：[lesson_46_langsmith_dataset.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_46_langsmith_dataset.py)。

## 一、为什么需要数据集

零散的测试问题容易丢失，数据集可以保存：

- 输入问题；
- 参考答案或关键词；
- 期望工具；
- 安全标签；
- 评估版本；
- 历史实验结果。

这样就能比较不同 Prompt、模型和检索器版本。

## 二、定义数据集样例

```python
@dataclass(frozen=True)
class DatasetExample:
    question: str
    reference_keywords: tuple[str, ...]
```

样例：

```python
DATASET = (
    DatasetExample(
        "什么是 Runnable？",
        ("Runnable", "链"),
    ),
)
```

## 三、可选上传到 LangSmith

```python
from langsmith import Client

client = Client()
dataset = client.create_dataset(
    dataset_name="langchain-study-46"
)
client.create_examples(
    inputs=[{"question": "什么是 Runnable？"}],
    outputs=[{"keywords": ["Runnable", "链"]}],
    dataset_id=dataset.id,
)
```

没有 LangSmith Key 时，本项目仍然运行本地评估，不会因为远程服务不可用而阻断学习。

## 四、在线评估

离线评估回答“发布前是否合格”，在线评估回答“上线后质量如何”。

线上可以监控：

- 工具调用错误；
- 用户反馈；
- 延迟；
- Token；
- 安全拦截；
- 引用覆盖率；
- 特定租户或特定版本的质量。

## 五、本步小结

```text
固定问题
  ↓
本地回归
  ↓
LangSmith 数据集
  ↓
线上追踪
  ↓
失败样例回流
  ↓
下一轮改进
```

