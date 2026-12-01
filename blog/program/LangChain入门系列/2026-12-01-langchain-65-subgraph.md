---
slug: /langchain/lesson-65-subgraph
title: "LangChain入门: 65 LangGraph Subgraph子图"
date: 2026-12-01
authors: peterlee
tags: [LangChain, LangGraph, Subgraph, Agent架构]
keywords: [LangChain入门, LangGraph Subgraph, Agent拆分, 子图, 状态隔离]
description: "学习把研究流程封装为 LangGraph Subgraph，让复杂 Agent 可以拆分、复用和独立测试。"
---

当 Agent 只有两个节点时，把所有逻辑放在一张图里很直观。

但企业 Agent 往往包含研究、写作、审核、发布等多个流程。继续把所有节点堆在一张图中，会越来越难维护。

第 65 课使用 Subgraph 拆分研究流程。

<!-- truncate -->

对应代码：[lesson_65_subgraph.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_65_subgraph.py)。

## 一、Subgraph 是什么

Subgraph 就是“图中的一张图”。

本课的结构是：

```text
父图：research -> write_answer

research 子图：collect_facts
```

父图只关心研究结果，不需要知道子图内部有多少节点。

## 二、定义子图状态

```python
class ResearchState(TypedDict, total=False):
    question: str
    facts: list[str]
```

研究子图只需要问题和事实列表：

```python
def build_research_subgraph():
    def collect_facts(state):
        question = state.get("question", "")
        return {
            "facts": [
                f"研究问题是：{question}",
                "Subgraph 可以封装可复用的子流程。",
            ]
        }

    graph = StateGraph(ResearchState)
    graph.add_node("collect_facts", collect_facts)
    graph.add_edge(START, "collect_facts")
    graph.add_edge("collect_facts", END)
    return graph.compile()
```

子图可以拥有自己的状态模型，这让模块边界更清楚。

## 三、父图调用子图

父图中的 ```research``` 节点调用子图：

```python
def research(state):
    result = research_subgraph.invoke(
        {"question": state["question"]}
    )
    return {"facts": result["facts"]}
```

父图接收到子图返回的 ```facts``` 后，再交给写作节点生成答案。

这是一种非常适合团队协作的结构：

- 研究团队维护研究子图；
- 写作团队维护写作节点；
- 父图负责整体流程和路由。

## 四、什么时候应该拆成 Subgraph

适合拆分的情况：

- 一组节点有独立的业务目的；
- 一个流程会被多个 Agent 复用；
- 子流程需要独立测试；
- 子流程有自己的状态模型；
- 子流程未来可能独立部署。

不必拆分的情况：

- 只有一个非常简单的函数；
- 拆分后参数传递比业务逻辑更复杂；
- 没有复用和独立演进的需求。

## 五、Subgraph 和普通函数的区别

普通函数只是一次函数调用，而 Subgraph 本身拥有：

- 节点和边；
- 条件路由；
- 状态；
- 检查点边界；
- 中断和恢复能力。

如果一个流程未来需要独立重试、暂停或恢复，Subgraph 通常比普通函数更合适。

## 六、运行示例

```bash
uv run python main.py --step 65 --question "如何拆分企业知识库 Agent"
```

输出中的“子图事实数量”说明父图已经成功接收了子图结果。

## 七、本步小结

Subgraph 的核心价值是控制复杂度：让每个 Agent 负责一件清楚的事，再由父图把它们组合起来。

第 65 课代码位于 ```lessons/lesson_65_subgraph.py```。

