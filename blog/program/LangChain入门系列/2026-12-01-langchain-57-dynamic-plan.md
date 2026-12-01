---
slug: /langchain/lesson-57-dynamic-plan
title: "LangChain入门: 57 LangGraph 动态任务规划与并行分发"
date: 2026-12-01
authors: peterlee
tags: [LangChain, LangGraph, Agent, 任务规划, 并行]
keywords: [LangChain入门, LangGraph Send, 动态规划, Map Reduce, 并行任务, 状态聚合]
description: "使用 LangGraph Send 动态拆分任务，让多个 Worker 并行处理子任务，再由汇总节点合并结果。"
---

固定流程只能处理固定问题。

如果用户的问题不同，Agent 应该先规划子任务，再动态创建 Worker。

第 57 步学习 LangGraph 的 Send 和列表聚合。

<!-- truncate -->

对应代码：[lesson_57_dynamic_plan.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_57_dynamic_plan.py)。

## 一、固定流程的限制

固定图：

```text
问题 → 检索 → 写作 → 输出
```

动态规划：

```text
问题
  ↓
Planner 拆分
  ├── 子任务 A
  ├── 子任务 B
  └── 子任务 C
        ↓
      并行 Worker
        ↓
      Summarizer
```

子任务数量和内容可以随问题变化。

## 二、Planner

Planner 先把问题拆成步骤：

```python
def planner(state):
    question = state["question"]
    return {
        "steps": [
            f"检索：{question}",
            "整理重点",
            "检查遗漏",
        ]
    }
```

真实项目中，steps 可以由模型生成，但必须限制最大数量和每个步骤长度。

## 三、Send 动态分发

```python
from langgraph.types import Send

def dispatch(state):
    return [
        Send("worker", {"steps": [step]})
        for step in state["steps"]
    ]
```

每个 Send 都会创建一次 Worker 执行。

如果有 10 个步骤，就会产生 10 个 Worker 分支。

## 四、列表聚合

PlanState 中使用 Annotated：

```python
results: Annotated[list[str], operator.add]
```

多个 Worker 返回的列表会自动合并。

```text
Worker A → ["结果 A"]
Worker B → ["结果 B"]
Worker C → ["结果 C"]

最终 → ["结果 A", "结果 B", "结果 C"]
```

## 五、限制动态任务

动态规划必须设置边界：

- 最多拆分多少个步骤；
- 单个步骤最大长度；
- 允许哪些工具；
- 最大总 Token；
- 最大总耗时；
- 某个 Worker 失败如何处理。

否则模型可能不断拆分任务，产生成本失控。

## 六、Map-Reduce 思维

这套模式就是 Map-Reduce：

```text
Map：多个 Worker 分别处理
Reduce：汇总节点合并结果
```

它适合：

- 多文档摘要；
- 多来源检索；
- 多项指标计算；
- 多个代码文件审查。

## 七、本步运行

```bash
uv run python main.py --step 57 --question "学习 Agent"
```

输出包含 3 个拆分任务以及汇总结果。

## 八、本步小结

Send 解决“如何动态创建分支”。

Annotated 列表聚合解决“如何合并多个 Worker 结果”。

下一步会学习如何在 MCP 工具真正执行前增加网关策略。

