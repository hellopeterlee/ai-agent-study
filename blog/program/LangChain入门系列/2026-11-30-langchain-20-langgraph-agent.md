---
slug: /langchain/lesson-20-langgraph-agent
title: "LangChain入门: 20 用 LangGraph 编排 Agent"
date: 2026-11-30
authors: peterlee
tags: [LangChain, LangGraph, AI, Agent]
keywords: [LangChain入门, LangGraph Agent, ToolNode, tools_condition, StateGraph]
description: "从零理解如何使用 LangGraph 编排一个可以循环调用工具的 Agent。"
---

第 19 步我们学会了 Tool Calling：模型可以提出工具调用，Python 程序执行工具，再把结果交回模型。

<!-- truncate -->

对应代码：[lesson_20_langgraph_agent.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_20_langgraph_agent.py)。

但是第 19 步的流程是手写的：

```text
第一次调用模型
  ↓
手动执行工具
  ↓
第二次调用模型
  ↓
结束
```

如果以后有多个工具、多个判断条件和多轮循环，继续手写 if/else 会越来越难维护。

第 20 步使用 LangGraph 把这个流程画成一张图：

```text
START
  ↓
agent：模型决定下一步
  ↓
需要工具？——否——→ END
  ↓ 是
tools：执行工具
  ↓
回到 agent
```

这就是一个最小 Agent。

## 一、这一课要解决什么问题

上一课大概写了这样的代码：

```python
first_response = model_with_tools.invoke(messages)

if first_response.tool_calls:
    tool_messages = execute_tool_calls(first_response)
    final_response = model_with_tools.invoke(
        [*messages, first_response, *tool_messages]
    )
```

它在只有一轮工具调用时很直观，但有几个问题：

- 工具调用逻辑和业务代码混在一起
- 想支持第二轮工具调用时，需要继续嵌套代码
- 想增加条件分支时，if/else 会越来越多
- 想保存每一步消息时，需要自己管理状态
- 想观察模型执行到了哪一步时，没有统一结构

LangGraph 的解决思路是：

> 把每个动作写成节点，把节点之间的跳转写成边，把整个过程交给图来执行。

本课的图里有两个业务节点：

- agent：调用模型，让模型决定下一步
- tools：执行模型请求的工具

## 二、什么是 Agent

初学时不要把 Agent 想得过于神秘。一个最基础的 Agent 就是一个循环：

```text
读取当前状态
  ↓
调用模型
  ↓
模型决定：
  ├─ 直接回答
  └─ 调用工具
        ↓
      执行工具
        ↓
      更新状态
        ↓
      回到模型
```

普通 Chain 的流程通常是固定的：

```text
Prompt → Model → Parser → 结束
```

Agent 的流程可以根据模型输出变化：

```text
Model → 不需要工具 → 结束
Model → 需要工具 → Tool → Model → ...
```

因此 Agent 的关键能力是：

- 保存当前状态
- 让模型决定下一步
- 允许程序执行工具
- 把工具结果交回模型
- 在满足条件时结束循环

## 三、先画出本课的图

本课的图可以表示为：

```text
       ┌──────────────┐
       │    START     │
       └──────┬───────┘
              ↓
       ┌──────────────┐
       │    agent     │
       │  调用模型     │
       └──────┬───────┘
              │
       是否需要工具？
          │        │
        是│        │否
          ↓        ↓
   ┌──────────┐   END
   │  tools   │
   │ 执行工具  │
   └────┬─────┘
        │
        └────────→ agent
```

一句话就是：

```text
START → agent → tools → agent → END
```

agent 到 tools 的边是条件边：

- 模型返回 tool_calls：走 tools
- 模型没有返回 tool_calls：走 END

## 四、定义图的状态

本课使用 LangGraph 自带的 MessagesState：

```python
from langgraph.graph import MessagesState, StateGraph

graph = StateGraph(MessagesState)
```

MessagesState 可以理解为：

```python
{
    "messages": [
        HumanMessage(...),
        AIMessage(...),
        ToolMessage(...),
        AIMessage(...),
    ]
}
```

模型第二次调用时必须知道完整上下文：

```text
用户问了什么
模型请求了什么工具
工具返回了什么
模型现在应该如何回答
```

MessagesState 还知道如何合并消息。当节点返回：

```python
{"messages": [response]}
```

LangGraph 会把新消息追加到列表，而不是覆盖旧消息。所以状态会逐步变成：

```text
HumanMessage
HumanMessage + AIMessage
HumanMessage + AIMessage + ToolMessage
HumanMessage + AIMessage + ToolMessage + AIMessage
```

## 五、定义 agent 节点

agent 节点的职责只有一个：调用模型。

```python
def call_model(state: MessagesState):
    response = model_with_tools.invoke(state["messages"])
    return {"messages": [response]}
```

第一次执行时，state["messages"] 里通常只有用户问题：

```python
[
    HumanMessage(content="请查询北京的天气")
]
```

工具执行之后再次回到 agent 时，消息会变成：

```python
[
    HumanMessage(...),
    AIMessage(tool_calls=[...]),
    ToolMessage(...),
]
```

节点不需要自己拼接完整消息列表，只返回新增的消息即可。

## 六、定义 tools 节点

LangGraph 提供了一个现成节点：ToolNode。

```python
from langgraph.prebuilt import ToolNode

graph.add_node("tools", ToolNode(TOOLS))
```

TOOLS 复用第 19 步的工具：

```python
from lessons.lesson_19_tool_calling import TOOLS
```

ToolNode 会自动完成：

1. 读取最后一条 AIMessage
2. 找到其中的 tool_calls
3. 根据工具名称查找工具
4. 使用模型提供的参数执行工具
5. 把结果包装成 ToolMessage
6. 把结果写回图的状态

所以，第 19 步手动编写的 execute_tool_calls，在本课交给了 ToolNode。

## 七、连接 START、条件边和 END

先连接开始节点：

```python
from langgraph.graph import START

graph.add_edge(START, "agent")
```

然后使用 LangGraph 提供的 tools_condition：

```python
from langgraph.prebuilt import tools_condition

graph.add_conditional_edges("agent", tools_condition)
```

tools_condition 会检查最后一条 AIMessage：

- 有 tool_calls，返回 tools
- 没有 tool_calls，返回 __end__

可以把它理解成：

```python
if last_message.tool_calls:
    return "tools"
return END
```

最后把 tools 连回 agent：

```python
graph.add_edge("tools", "agent")
```

这条边是 Agent 循环的关键。如果没有它，流程会在 tools 之后结束，模型就没有机会阅读工具结果。

有了它，流程就是：

```text
agent → tools → agent
```

第二次进入 agent 时，模型会看到 ToolMessage，然后：

- 直接回答：走 END
- 继续调用工具：再次走 tools

## 八、编译图

节点和边添加完成后，需要编译：

```python
from langgraph.checkpoint.memory import InMemorySaver

graph = graph.compile(checkpointer=InMemorySaver())
```

编译之后得到的 graph 才可以调用。

InMemorySaver 适合学习和本地调试：

- 不需要安装数据库
- 配置简单
- 方便观察消息变化
- 程序结束后数据会消失

生产环境需要使用持久化 Checkpointer，例如数据库或其他可靠存储。

## 九、thread_id 有什么用

调用带 Checkpointer 的图时，需要传入 thread_id：

```python
config = {
    "configurable": {
        "thread_id": "lesson-20"
    }
}
```

thread_id 可以理解为“这一轮对话的编号”。

不同 thread_id 代表不同会话：

```text
user-1001-session-a → 用户 A 的对话
user-1002-session-b → 用户 B 的对话
```

本课使用 InMemorySaver 做演示。如果要保存多用户会话，需要：

- 使用稳定的用户或会话 ID
- 使用持久化 Checkpointer
- 设计数据过期和清理策略
- 保证不同用户不共享 thread_id

## 十、recursion_limit 是什么

Agent 是一个循环，所以最好设置最大循环次数：

```python
config = {
    "configurable": {"thread_id": "lesson-20"},
    "recursion_limit": 8,
}
```

它可以防止：

```text
模型一直调用工具
工具一直返回结果
模型又继续调用工具
图永远无法结束
```

生产环境还应该增加：

- 单个工具的超时时间
- 单次请求的总耗时限制
- 工具调用次数限制
- 失败重试次数限制
- 日志和监控

## 十一、完整代码

本课源码是：

```text
lessons/lesson_20_langgraph_agent.py
```

完整代码如下：

```python
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from schemas import SyncChatRequest

from .lesson_19_tool_calling import TOOLS


def build_agent_graph(model: Any):
    model_with_tools = model.bind_tools(TOOLS)

    def call_model(state: MessagesState):
        response = model_with_tools.invoke(state["messages"])
        return {"messages": [response]}

    graph = StateGraph(MessagesState)
    graph.add_node("agent", call_model)
    graph.add_node("tools", ToolNode(TOOLS))

    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition)
    graph.add_edge("tools", "agent")

    return graph.compile(checkpointer=InMemorySaver())


def run(model: Any, request: SyncChatRequest) -> None:
    graph = build_agent_graph(model)
    config = {
        "configurable": {"thread_id": "lesson-20"},
        "recursion_limit": 8,
    }

    final_state = None
    for state in graph.stream(
        {"messages": [HumanMessage(content=request.question)]},
        config,
        stream_mode="values",
    ):
        final_state = state
        latest_message = state["messages"][-1]
        print(f"当前消息类型: {type(latest_message).__name__}")

        if isinstance(latest_message, AIMessage):
            if latest_message.tool_calls:
                print(f"Agent 决定调用工具: {latest_message.tool_calls}")
        elif latest_message.type == "tool":
            print(f"工具节点返回: {latest_message.content}")

    if final_state is not None:
        final_message = final_state["messages"][-1]
        print(f"Agent 最终回答: {final_message.content}")
```

逐行理解核心部分：

```python
graph.add_node("agent", call_model)
```

注册模型节点。

```python
graph.add_node("tools", ToolNode(TOOLS))
```

注册工具节点。

```python
graph.add_edge(START, "agent")
```

从 agent 开始执行。

```python
graph.add_conditional_edges("agent", tools_condition)
```

模型需要工具时进入 tools，不需要工具时结束。

```python
graph.add_edge("tools", "agent")
```

工具执行后重新回到模型。

## 十二、如何运行

在项目根目录执行：

```bash
uv run python main.py --step 20 --question "请查询北京的天气，并告诉我 LangChain 学到哪一步了"
```

或者：

```bash
.venv/bin/python main.py --step 20 --question "请查询北京的天气，并告诉我 LangChain 学到哪一步了"
```

你会看到类似输出：

```text
=== 第 20 步：LangGraph Agent 循环 ===
流程：START → agent → tools → agent → END
当前消息类型: HumanMessage
当前消息类型: AIMessage
Agent 决定调用工具: [...]
当前消息类型: ToolMessage
工具节点返回: ...
当前消息类型: AIMessage
Agent 最终回答: ...
```

消息类型变化对应图的执行过程：

```text
HumanMessage
  ↓
agent 产生 AIMessage
  ↓
tools 产生 ToolMessage
  ↓
agent 产生最终 AIMessage
```

## 十三、为什么第 20 步比第 19 步更像 Agent

第 19 步是手动写死的两次调用：

```python
第一次模型调用
if 有工具:
    执行工具
    第二次模型调用
```

第 20 步由图控制：

```python
agent
  ↓ 条件判断
tools 或 END
  ↓
tools 再回到 agent
```

以后要增加新的能力，可以继续增加节点：

```text
agent
  ├─ tools：调用普通工具
  ├─ search：搜索互联网
  ├─ approval：等待人工确认
  └─ fallback：处理失败情况
```

这就是 LangGraph 适合编排 Agent 的原因：流程结构清晰，每个节点职责单一，分支和循环都能明确表达。

## 十四、常见问题

### 1. 为什么 Agent 会无限循环

常见原因有：

- 模型每次都继续返回 tool_calls
- 工具结果没有正确写入 ToolMessage
- tool_call_id 不匹配
- 工具描述让模型误以为还缺少信息
- 没有设置 recursion_limit

可以先设置较小的限制，同时打印每一轮的 AIMessage 和 ToolMessage，观察循环卡在哪里。

### 2. ToolNode 会不会执行任意工具

不会。ToolNode 只会执行传给它的工具：

```python
ToolNode(TOOLS)
```

所以工具表本身就是白名单。不要把不受控制的函数直接放进工具列表。

### 3. agent 节点和 tools 节点为什么要分开

因为职责不同：

- agent 负责理解问题和做决策
- tools 负责执行具体动作

分开以后，后续更容易增加日志、权限、重试和人工确认。

### 4. stream_mode="values" 做了什么

它让 graph.stream 每次返回当前完整状态：

```python
for state in graph.stream(..., stream_mode="values"):
    print(state)
```

它和第 5 步学习的模型流式输出不是一回事：

- 模型 stream：输出答案的文字片段
- LangGraph stream：输出图执行过程或状态变化

### 5. Agent 是否一定会调用工具

不一定。

如果用户问“什么是 LangChain”，图可能是：

```text
START → agent → END
```

如果用户问“请查询北京天气”，图才会是：

```text
START → agent → tools → agent → END
```

## 十五、安全和生产环境注意事项

学习项目使用固定天气字典，生产系统可能要调用真实 API 或数据库。此时要特别注意：

- 工具参数必须校验
- 工具权限必须最小化
- 数据库工具优先只读
- 删除、转账、发消息等操作增加人工确认
- 外部 HTTP 请求设置超时
- 工具错误不能泄露密钥和内部堆栈
- 保存完整的 Agent 执行轨迹
- 设置最大循环次数和总耗时
- 不要让模型直接执行 eval、shell 或任意 SQL

成熟的 Agent 不是工具越多越好，而是权限边界越清楚越好。

## 十六、本课小练习

### 练习 1：增加一个计算工具

在第 19 步中增加 add_numbers 工具，让第 20 步复用它：

```python
@tool
def add_numbers(left: int, right: int) -> str:
    """计算两个整数的和。"""

    return str(left + right)
```

观察 Agent 是否可以自动选择计算工具。

### 练习 2：增加一个失败工具

让工具主动抛出异常，观察 ToolNode 如何处理错误。然后尝试配置 ToolNode 的 handle_tool_errors 参数。

### 练习 3：增加人工确认节点

对于删除文件、发送邮件等高风险工具，不要让 Agent 直接执行。可以增加 approval 节点：

```text
agent → approval → tools → agent
```

这会引出 LangGraph 的人工介入和暂停恢复能力。

## 十七、总结

本课的核心结构是：

```text
状态：保存全部消息
agent：调用模型并做决策
tools：执行模型请求的工具
条件边：决定继续、调用工具还是结束
checkpointer：保存运行状态
thread_id：区分不同会话
recursion_limit：保护循环不会失控
```

最小 Agent 图可以写成：

```python
graph.add_edge(START, "agent")
graph.add_conditional_edges("agent", tools_condition)
graph.add_edge("tools", "agent")
```

它的意思是：

```text
从 agent 开始；
模型需要工具就进入 tools，否则结束；
工具执行后再回到 agent。
```

第 19 步是“模型能够调用工具”，第 20 步则是“程序能够循环编排工具调用”。下一步可以继续学习 Agent 的记忆、人工确认、错误重试和持久化执行。

