---
slug: /langchain/lesson-30-multi-agent
title: "LangChain入门: 30 用 LangGraph 编排多 Agent 协作"
date: 2026-12-01
authors: peterlee
tags: [LangChain, LangGraph, AI, Agent, 多Agent, 工作流]
keywords: [LangChain入门, 多Agent协作, Planner, Researcher, Writer, LangGraph状态]
description: "用 Planner、Researcher 和 Writer 三个角色搭建多 Agent 工作流，理解角色分工、共享状态和顺序编排。"
---

前面我们主要构建的是一个 Agent。

<!-- truncate -->

对应代码：[lesson_30_multi_agent.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_30_multi_agent.py)。

它接收问题、决定是否调用工具，然后生成答案。当任务变复杂时，一个 Agent 可能要同时负责拆解任务、搜集资料、判断资料质量、组织结构和撰写答案。

把所有职责塞进一个 Prompt，往往会越来越难维护。

第 30 步把任务拆给三个角色：

```text
Planner → Researcher → Writer
```

这就是多 Agent 协作的最小示例。

## 一、什么是多 Agent

多 Agent 不一定意味着启动三个完全独立的服务器。在学习项目里，它可以只是三个有不同职责的模型调用：

- Planner：制定计划；
- Researcher：根据计划整理资料；
- Writer：根据资料写最终答案。

它们共享一个 LangGraph 状态：

```text
question
  ↓
Planner 写入 plan
  ↓
Researcher 读取 question + plan，写入 research
  ↓
Writer 读取 question + research，写入 answer
```

## 二、先定义共享状态

```python
class CollaborationState(TypedDict, total=False):
    question: str
    plan: str
    research: str
    answer: str
```

状态就是角色之间的“交接单”。Planner 不需要直接调用 Researcher，它只要把 plan 写入状态，下一条边会把状态交给 Researcher。

## 三、Planner 只负责拆任务

```python
def planner(state):
    response = model.invoke(
        [
            SystemMessage(
                content=(
                    "你是 Planner。把用户问题拆成 2 到 4 个"
                    "清晰的研究要点，只输出计划。"
                )
            ),
            HumanMessage(content=state["question"]),
        ]
    )
    return {"plan": str(response.content)}
```

这一步不要要求 Planner 同时写最终答案。职责越单一，Prompt 越容易写，输出也越容易检查。

## 四、Researcher 负责整理资料

```python
def researcher(state):
    response = model.invoke(
        [
            SystemMessage(
                content=(
                    "你是 Researcher。根据用户问题和研究计划，"
                    "整理适合初学者理解的事实。"
                )
            ),
            HumanMessage(
                content=(
                    f"用户问题：{state['question']}\n"
                    f"研究计划：{state['plan']}"
                )
            ),
        ]
    )
    return {"research": str(response.content)}
```

在真实项目中，Researcher 还可以接入搜索工具、RAG 检索器、数据库、MCP 工具或多个领域专家。

## 五、Writer 负责最终表达

```python
def writer(state):
    response = model.invoke(
        [
            SystemMessage(
                content=(
                    "你是 Writer。根据研究结果回答用户，"
                    "不要提到内部角色。先给结论，再分点解释。"
                )
            ),
            HumanMessage(
                content=(
                    f"用户问题：{state['question']}\n"
                    f"研究结果：{state['research']}"
                )
            ),
        ]
    )
    return {"answer": str(response.content)}
```

Writer 的输入优先来自 Researcher 的结果，而不是重新自由发挥，可以减少无依据扩写。

## 六、用 LangGraph 连接角色

```python
graph = StateGraph(CollaborationState)
graph.add_node("planner", planner)
graph.add_node("researcher", researcher)
graph.add_node("writer", writer)

graph.add_edge(START, "planner")
graph.add_edge("planner", "researcher")
graph.add_edge("researcher", "writer")
graph.add_edge("writer", END)

app = graph.compile()
```

图的结构是：

```text
START → planner → researcher → writer → END
```

## 七、多 Agent 的优点和代价

优点：

- 每个角色职责清晰；
- Prompt 容易单独测试；
- 可以替换某一个角色；
- 复杂任务更容易观察中间结果；
- 不同角色可以使用不同模型。

代价：

- 模型调用次数增加；
- 延迟和费用增加；
- 角色之间可能重复工作；
- 状态设计变复杂；
- 一个角色输出错误会影响后续角色。

不要为了“看起来高级”就拆成很多 Agent。先问：这个职责是否真的需要独立的 Prompt、工具或权限？

## 八、串行和并行怎么选择

本课是串行，因为计划完成后才能研究，研究完成后才能写作。

如果两个研究任务互不依赖，就可以改成：

```text
              ┌── researcher_a ──┐
planner ──────┤                  ├── writer
              └── researcher_b ──┘
```

这时可以结合第 25 步的异步并发和第 26 步的并发限制。

## 九、如何运行

```bash
uv run python main.py --step 30 \
  --question "如何设计一个可维护的 RAG Agent？"
```

终端会打印 Planner 计划、Researcher 资料和 Writer 最终回答。中间结果可以帮助你判断问题到底出在计划、研究还是表达阶段。

## 十、本步小结

多 Agent 的核心不是模型越多越好，而是：

```text
明确角色
设计共享状态
定义交接边界
观察每一步输出
衡量额外成本
```

LangGraph 的价值，就是把这些角色和交接关系写成一张可以执行、调试和持久化的图。

