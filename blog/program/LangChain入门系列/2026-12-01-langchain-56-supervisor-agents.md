---
slug: /langchain/lesson-56-supervisor-agents
title: "LangChain入门: 56 Supervisor 多 Agent 协作"
date: 2026-12-01
authors: peterlee
tags: [LangChain, LangGraph, Multi-Agent, Supervisor]
keywords: [LangChain入门, Supervisor Agent, 多Agent协作, Agent路由, LangGraph StateGraph]
description: "使用 Supervisor 统一路由 Researcher 和 Writer，理解多 Agent 的职责拆分与共享状态。"
---

当一个 Agent 同时负责检索、写作、审核和工具调用时，系统会越来越难维护。

第 56 步使用 Supervisor 把任务路由给不同的专业 Agent。

<!-- truncate -->

对应代码：[lesson_56_supervisor_agents.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_56_supervisor_agents.py)。

## 一、为什么要拆分 Agent

单 Agent 模式：

```text
一个 Agent
  ├── 检索
  ├── 写作
  ├── 审核
  └── 工具调用
```

多 Agent 模式：

```text
Supervisor
  ├── Researcher
  └── Writer
```

每个 Agent 只负责一类工作，职责更清晰。

## 二、共享状态

第 56 课使用 SupervisorState：

```python
class SupervisorState(TypedDict, total=False):
    question: str
    route: str
    research: str
    draft: str
    answer: str
```

Supervisor 写入 route，Researcher 写入 research，Writer 写入 answer。

这样每个节点只修改自己负责的字段。

## 三、Supervisor 做什么

Supervisor 不一定要生成最终答案，它的主要职责是：

- 判断任务类型；
- 选择下一个 Agent；
- 检查当前状态；
- 决定是否结束。

示例：

```python
def supervisor(state):
    return {
        "route": "research"
        if state.get("question")
        else "finish"
    }
```

生产环境中，route 通常由模型或规则共同决定。

## 四、条件路由

LangGraph 使用条件边：

```python
graph.add_conditional_edges(
    "supervisor",
    route,
    {
        "research": "researcher",
        "finish": "finish",
    },
)
```

这比把所有逻辑写在一个大函数中更容易测试。

## 五、Researcher 和 Writer

Researcher 负责准备资料：

```python
def researcher(state):
    return {
        "research": f"研究结论：{state['question']}"
    }
```

Writer 只读取研究结果：

```python
def writer(state):
    answer = f"根据资料，{state['research']}"
    return {"draft": answer, "answer": answer}
```

两个 Agent 之间通过图状态传递信息，而不是直接互相调用。

## 六、什么时候适合多 Agent

适合：

- 任务有明显专业分工；
- 不同角色需要不同工具；
- 需要独立测试每个角色；
- 需要控制某些 Agent 的权限。

不适合：

- 任务非常简单；
- Agent 之间没有边界；
- 只是为了“看起来高级”而拆分。

多 Agent 会增加延迟、成本和状态复杂度。

## 七、本步运行

```bash
uv run python main.py --step 56 --question "解释 LangGraph"
```

可以看到 Supervisor 先路由到 Researcher，再交给 Writer 汇总。

## 八、本步小结

多 Agent 的关键不是 Agent 数量，而是：

- 明确角色；
- 明确输入输出；
- 明确共享状态；
- 明确路由条件；
- 明确权限边界。

下一步会学习如何动态拆分任务，并行执行多个子任务。

