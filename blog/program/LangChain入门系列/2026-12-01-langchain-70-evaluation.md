---
slug: /langchain/lesson-70-evaluation
title: "LangChain入门: 70 Agent数据集与回归评测"
date: 2026-12-01
authors: peterlee
tags: [LangChain, Agent, 评测, 回归测试, LangSmith]
keywords: [LangChain入门, Agent评测, Evaluation Dataset, 关键词评估, 回归门禁]
description: "学习建立固定评测数据集，在代码变更后自动检查 Agent 是否仍然覆盖关键知识点。"
---

Agent 的答案不是传统函数那样只有一个固定返回值，因此不能只靠几个单元测试判断质量。

更实用的方式是准备一组问题和期望条件，每次修改 Prompt、模型或检索策略后重新评测。

<!-- truncate -->

对应代码：[lesson_70_evaluation.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_70_evaluation.py)。

## 一、评测数据集

第 70 课使用 ```EvaluationCase```：

```python
@dataclass(frozen=True)
class EvaluationCase:
    case_id: str
    question: str
    required_keywords: tuple[str, ...]
```

示例数据：

```python
DEFAULT_DATASET = (
    EvaluationCase(
        "runnable",
        "什么是 Runnable？",
        ("Runnable", "链"),
    ),
    EvaluationCase(
        "graph",
        "什么是 LangGraph？",
        ("LangGraph", "节点"),
    ),
)
```

每条样例都有稳定的 ```case_id```，失败时可以快速定位。

## 二、最小关键词评估器

本课先使用容易理解的关键词评估：

```python
answer = answer_fn(case.question).lower()
passed = all(
    keyword.lower() in answer
    for keyword in case.required_keywords
)
```

关键词评估不是最终答案质量，但适合入门，因为：

- 不需要额外评估模型；
- 结果确定；
- 运行速度快；
- 很容易加入 CI。

## 三、生成评测报告

```python
@dataclass(frozen=True)
class EvaluationReport:
    total: int
    passed: int
    score: float
    failures: tuple[str, ...]
```

输出：

```text
评测结果: 3/3 | 得分: 100%
失败样例: 无
```

如果出现失败，发布门禁就可以阻止部署。

## 四、评测不应该只看关键词

生产环境还要增加：

- 引用是否来自正确文档；
- 事实是否与参考答案一致；
- 是否包含危险建议；
- 是否泄露其他租户信息；
- 答案是否足够简洁；
- 延迟和 Token 是否超标。

可以将确定性规则评估和 LLM-as-a-Judge 组合，但评估模型本身也需要测试。

## 五、回归评测流程

一次完整流程可以是：

```text
修改 Prompt
  -> 运行固定数据集
  -> 计算通过率
  -> 查看失败样例
  -> 通过门槛后发布
```

不要只在效果变好时看评测，也要关注是否有旧功能退化。

## 六、本步小结

评测数据集相当于 Agent 项目的“回归测试集”。第 70 课先用关键词建立第一道门槛，后续可以接 LangSmith 数据集、人工标注和更复杂的评估器。

第 70 课代码位于 ```lessons/lesson_70_evaluation.py```。

