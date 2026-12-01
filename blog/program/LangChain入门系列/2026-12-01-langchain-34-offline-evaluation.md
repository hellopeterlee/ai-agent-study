---
slug: /langchain/lesson-34-offline-evaluation
title: "LangChain入门: 34 使用固定数据集做离线评估"
date: 2026-12-01
authors: peterlee
tags: [LangChain, LangSmith, AI, Agent, 评估, 回归测试]
keywords: [LangChain入门, 离线评估, 回归测试, EvaluationCase, 关键词评分, 发布阈值]
description: "使用固定问题集和确定性评分器评估 Agent，建立修改 Prompt、模型或工具后的回归检查流程。"
---

第 28 步我们认识了 LangSmith 的追踪和评估。

第 33 步我们又学会了自动化测试。

第 34 步把两者组合起来：准备一组固定问题，每次修改 Agent 后重新运行，判断质量是否发生退化。

<!-- truncate -->

对应代码：[lesson_34_offline_evaluation.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_34_offline_evaluation.py)。

## 一、什么是离线评估

离线评估就是在发布前，拿一组已经准备好的问题测试当前版本。

```text
固定问题集
  ↓
运行当前 Agent
  ↓
得到回答
  ↓
评分
  ↓
和历史版本比较
```

它和线上监控不同：

| 类型 | 时间 | 目的 |
| --- | --- | --- |
| 离线评估 | 发布前 | 判断新版本能不能发布 |
| 在线评估 | 发布后 | 观察真实请求质量 |
| 单元测试 | 每次提交 | 检查确定性代码 |
| 人工抽查 | 定期进行 | 发现自动指标遗漏的问题 |

## 二、先定义评估样例

本课使用一个简单的数据结构：

```python
@dataclass(frozen=True)
class EvaluationCase:
    question: str
    required_keywords: tuple[str, ...]
```

样例：

```python
CASES = (
    EvaluationCase(
        "什么是 Runnable？",
        ("Runnable", "链"),
    ),
    EvaluationCase(
        "LangGraph 的节点和边分别是什么？",
        ("节点", "边"),
    ),
)
```

后续可以把它扩展为参考答案、期望工具、期望引用来源、安全标签、最大延迟和最大 Token 数。

## 三、确定性关键词评分

学习阶段先写一个容易理解的评分器：

```python
def keyword_score(
    answer: str,
    required_keywords: tuple[str, ...],
) -> float:
    if not required_keywords:
        return 1.0

    hits = sum(
        keyword.lower() in answer.lower()
        for keyword in required_keywords
    )
    return hits / len(required_keywords)
```

如果两个关键词命中一个，得分就是 50%。

这个评分器不理解语义，但具备结果稳定、不需要额外模型、成本低和适合 CI 等优点。

## 四、评估报告

运行所有样例：

```python
report = evaluate_chain(answer_question, cases)

for item in report["results"]:
    print(
        f"评估问题: {item['question']} "
        f"| 得分: {item['score']:.0%}"
    )

print(f"平均得分: {report['average']:.0%}")
```

不要只看平均分。例如：

```text
样例 A：100%
样例 B：100%
样例 C：0%
平均分：67%
```

平均分告诉你整体是否退化，失败样例告诉你应该修哪里。

## 五、设置发布阈值

可以设置一个简单阈值：

```python
if report["average"] >= 0.8:
    print("可以进入下一步验证")
else:
    print("未达到发布阈值")
```

真实项目通常还需要更多门槛：

- 安全测试不能有失败；
- 关键问题必须 100% 通过；
- 平均质量不能低于基线；
- 延迟不能超过预算；
- 成本不能超过预算。

## 六、数据集应该如何增长

第一版数据集可以只有 5 个问题，之后逐渐加入：

1. 基础概念；
2. 常见用户问题；
3. 历史上答错的问题；
4. 边界问题；
5. Prompt Injection；
6. 工具调用问题；
7. RAG 无答案问题；
8. 多轮会话问题。

最有价值的问题，往往是线上真实失败过的问题。

## 七、为什么不能只用关键词评分

关键词评分有明显局限：

- 同义词可能被误判；
- 关键词出现不代表回答正确；
- 回答可能包含多余甚至错误内容；
- 中文分词和大小写处理不够完善。

成熟评估通常组合：

```text
单元测试
  + 规则评分
  + LLM-as-a-Judge
  + 人工抽查
```

## 八、本步小结

```text
修改代码
  ↓
运行固定数据集
  ↓
查看失败样例
  ↓
修复并重新评估
  ↓
确认达到发布阈值
```

没有评估集的 Agent，只能凭感觉判断质量；有评估集，才可以比较版本和持续改进。

