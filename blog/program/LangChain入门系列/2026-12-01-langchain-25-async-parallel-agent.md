---
slug: /langchain/lesson-25-async-parallel-agent
title: "LangChain入门: 25 异步 Agent 与并发工具调用"
date: 2026-12-01
authors: peterlee
tags: [LangChain, LangGraph, AI, Agent, Async]
keywords: [LangChain入门, 异步 Agent, asyncio.gather, ainvoke, astream, 并发工具调用]
description: "从零理解 LangGraph 异步节点、ainvoke、astream 和 asyncio.gather，并发执行多个独立工具调用。"
---

第 24 步我们学会了观察 Agent 的执行轨迹。

<!-- truncate -->

对应代码：[lesson_25_async_parallel_agent.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_25_async_parallel_agent.py)。

现在可以进一步优化执行速度。

假设用户同时问：

```text
请同时查询北京的天气和 LangChain 的学习进度。
```

模型可能提出两个工具调用：

```text
get_weather
lookup_learning_progress
```

如果程序按顺序执行：

```text
执行 get_weather，耗时 0.4 秒
执行 lookup_learning_progress，耗时 0.4 秒
总耗时约 0.8 秒
```

如果两个工具互不依赖，就可以并发执行：

```text
同时执行 get_weather
同时执行 lookup_learning_progress
总耗时约 0.4 秒
```

第 25 步学习：

- Python 的 async 和 await
- LangChain 的 ainvoke
- LangGraph 的 astream
- asyncio.gather 并发执行
- 哪些工具可以并发
- 并发执行时如何处理错误和限流

## 一、什么是异步

先看同步代码：

```python
weather = get_weather("北京")
progress = get_learning_progress("LangChain")
```

同步执行时，第二行必须等待第一行完成。

异步代码可以表示为：

```python
weather_task = get_weather_async("北京")
progress_task = get_learning_progress_async("LangChain")

weather, progress = await asyncio.gather(
    weather_task,
    progress_task,
)
```

它的意思是：

- 两个任务都开始执行
- 当前任务等待时，让另一个任务继续
- 两个任务都完成后，再拿到结果

注意，异步不是“让 CPU 变成两倍快”。它主要适合等待网络、数据库、文件等 I/O 操作。

## 二、为什么 Agent 适合异步

Agent 经常需要调用外部服务：

- 天气 API
- 搜索 API
- 数据库
- 向量数据库
- 用户信息服务
- 支付或订单服务

这些操作大部分时间都在等待外部响应。

例如：

```text
模型调用：等待 1 秒
天气 API：等待 0.4 秒
学习进度 API：等待 0.4 秒
```

如果工具独立，串行执行大约需要：

```text
1 + 0.4 + 0.4 = 1.8 秒
```

并发执行大约需要：

```text
1 + max(0.4, 0.4) = 1.4 秒
```

工具越多，并发的收益越明显。

## 三、同步 API 和异步 API

前面学过同步调用：

```python
response = model.invoke(messages)
result = tool.invoke(args)
```

异步版本通常在名字前加 a：

```python
response = await model.ainvoke(messages)
result = await tool.ainvoke(args)
```

对应关系：

| 同步 | 异步 |
| --- | --- |
| invoke | ainvoke |
| stream | astream |
| batch | abatch |

调用异步函数时要注意两点：

### 1. 函数需要 async

```python
async def ask_model():
    ...
```

### 2. 等待结果需要 await

```python
response = await model.ainvoke(messages)
```

如果忘记 await，拿到的不是结果，而是一个 coroutine 对象。

## 四、asyncio.gather 是什么

asyncio.gather 可以同时等待多个异步任务：

```python
results = await asyncio.gather(
    task_a(),
    task_b(),
    task_c(),
)
```

结果顺序和传入任务的顺序一致：

```python
results[0]  # task_a 的结果
results[1]  # task_b 的结果
results[2]  # task_c 的结果
```

即使 task_b 比 task_a 更早完成，gather 仍然会按照传入顺序返回结果。

本课的核心代码：

```python
tool_messages = await asyncio.gather(
    *(invoke_tool_call(tool_call)
      for tool_call in last_message.tool_calls)
)
```

它把模型提出的多个工具调用一起交给事件循环。

## 五、定义两个带延迟的工具

为了明显观察并发效果，本课让每个工具模拟 0.4 秒延迟：

```python
from time import sleep
from langchain_core.tools import tool


@tool
def slow_weather(city: str) -> str:
    """查询城市天气，模拟一个耗时 0.4 秒的服务。"""

    sleep(0.4)
    return f"{city}：晴，12 到 24 摄氏度。"


@tool
def slow_learning_progress(topic: str) -> str:
    """查询学习进度，模拟一个耗时 0.4 秒的服务。"""

    sleep(0.4)
    return f"{topic}：已经学习模型调用、RAG、LangGraph 和 Tool Calling。"
```

这里的 sleep 只是为了模拟慢服务。生产代码通常是在等待 HTTP 或数据库响应。

## 六、BaseTool.ainvoke 如何处理同步工具

本课的工具函数本身是同步函数：

```python
def slow_weather(city: str) -> str:
    sleep(0.4)
    return "..."
```

但调用时使用：

```python
result = await selected_tool.ainvoke(args)
```

LangChain 的 BaseTool 会为同步工具提供异步调用入口。对于 I/O 型同步函数，它可以交给线程执行，从而不阻塞当前异步流程。

因此，两个工具可以这样并发：

```python
await asyncio.gather(
    slow_weather_tool.ainvoke(...),
    slow_learning_tool.ainvoke(...),
)
```

如果你能控制工具实现，更推荐直接使用真正的异步 HTTP 客户端或数据库客户端。

## 七、定义异步工具调用函数

本课先根据工具名称找到工具：

```python
TOOL_MAP = {
    item.name: item
    for item in AGENT_TOOLS
}
```

然后定义异步调用：

```python
async def invoke_tool_call(
    tool_call: dict[str, Any],
) -> ToolMessage:
    tool_name = tool_call["name"]
    selected_tool = TOOL_MAP.get(tool_name)

    if selected_tool is None:
        result = f"工具 {tool_name} 不存在。"
    else:
        result = await selected_tool.ainvoke(
            tool_call["args"]
        )

    return ToolMessage(
        content=str(result),
        tool_call_id=str(tool_call["id"]),
        name=tool_name,
    )
```

它和第 19 步的同步版本很像，区别是：

```python
selected_tool.invoke(...)
```

改成了：

```python
await selected_tool.ainvoke(...)
```

## 八、在 LangGraph 中定义异步节点

LangGraph 节点也可以定义成 async 函数：

```python
async def call_model(state: MessagesState):
    response = await model_with_tools.ainvoke(
        state["messages"]
    )
    return {"messages": [response]}
```

工具节点同样是异步的：

```python
async def execute_tools(state: MessagesState):
    last_message = state["messages"][-1]
    tool_messages = await asyncio.gather(
        *(
            invoke_tool_call(tool_call)
            for tool_call in last_message.tool_calls
        )
    )
    return {"messages": list(tool_messages)}
```

图结构仍然不变：

```text
START → agent → tools → agent → END
```

变化的是节点内部使用了异步调用。

## 九、记录并发耗时

为了观察并发效果，本课使用 perf_counter：

```python
from time import perf_counter

started_at = perf_counter()

tool_messages = await asyncio.gather(
    *(invoke_tool_call(call)
      for call in last_message.tool_calls)
)

elapsed = perf_counter() - started_at
print(f"并发执行耗时约 {elapsed:.2f} 秒")
```

两个工具分别延迟 0.4 秒时：

```text
串行：约 0.8 秒
并发：约 0.4 秒
```

本课真实运行结果约为 0.41 秒，说明两个工具确实是并发执行的。

## 十、完整代码

本课源码是：

```text
lessons/lesson_25_async_parallel_agent.py
```

核心代码如下：

```python
import asyncio
from time import perf_counter, sleep
from typing import Any

from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_core.tools import BaseTool, tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import tools_condition

from schemas import SyncChatRequest


@tool
def slow_weather(city: str) -> str:
    """查询城市天气，模拟一个耗时 0.4 秒的服务。"""

    sleep(0.4)
    return f"{city}：晴，12 到 24 摄氏度。"


@tool
def slow_learning_progress(topic: str) -> str:
    """查询学习进度，模拟一个耗时 0.4 秒的服务。"""

    sleep(0.4)
    return f"{topic}：已经学习模型调用、RAG、LangGraph 和 Tool Calling。"


AGENT_TOOLS: list[BaseTool] = [
    slow_weather,
    slow_learning_progress,
]
TOOL_MAP = {item.name: item for item in AGENT_TOOLS}


async def invoke_tool_call(
    tool_call: dict[str, Any],
) -> ToolMessage:
    tool_name = tool_call["name"]
    selected_tool = TOOL_MAP.get(tool_name)
    if selected_tool is None:
        result = f"工具 {tool_name} 不存在。"
    else:
        result = await selected_tool.ainvoke(tool_call["args"])

    return ToolMessage(
        content=str(result),
        tool_call_id=str(tool_call["id"]),
        name=tool_name,
    )


def build_async_agent_graph(model: Any):
    model_with_tools = model.bind_tools(AGENT_TOOLS)

    async def call_model(state: MessagesState):
        response = await model_with_tools.ainvoke(
            state["messages"]
        )
        return {"messages": [response]}

    async def execute_tools(state: MessagesState):
        last_message = state["messages"][-1]
        tool_messages = await asyncio.gather(
            *(
                invoke_tool_call(tool_call)
                for tool_call in last_message.tool_calls
            )
        )
        return {"messages": list(tool_messages)}

    graph = StateGraph(MessagesState)
    graph.add_node("agent", call_model)
    graph.add_node("tools", execute_tools)
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition)
    graph.add_edge("tools", "agent")
    return graph.compile(checkpointer=InMemorySaver())
```

异步调用入口：

```python
asyncio.run(
    run_agent_async(model, question)
)
```

asyncio.run 会创建事件循环，执行异步 Agent，完成后关闭事件循环。

## 十一、astream 和同步 stream 的区别

同步图使用：

```python
for update in graph.stream(...):
    print(update)
```

异步图使用：

```python
async for update in graph.astream(...):
    print(update)
```

对比：

| 同步 | 异步 |
| --- | --- |
| graph.invoke | await graph.ainvoke |
| graph.stream | graph.astream |
| for | async for |
| tool.invoke | await tool.ainvoke |

如果在异步函数中调用同步接口，可能阻塞整个事件循环：

```python
async def bad_node():
    result = slow_sync_function()
    return result
```

更好的方式是使用异步 API，或者把同步阻塞函数放到线程中执行。

## 十二、哪些工具可以并发

适合并发的工具通常满足：

- 互不依赖
- 不共享可变状态
- 不要求固定顺序
- 都是等待外部 I/O
- 同时执行不会产生冲突

例如：

```text
查询天气
查询学习进度
读取用户资料
搜索多个知识源
```

不适合直接并发的情况：

```text
先创建订单，再支付订单
先读取余额，再扣款
先申请锁，再修改数据
先获取 token，再调用需要 token 的接口
```

这些操作有前后依赖，应该顺序执行。

## 十三、并发工具的错误处理

asyncio.gather 默认遇到异常时会把异常抛出：

```python
results = await asyncio.gather(
    task_a(),
    task_b(),
)
```

如果 task_a 失败，整个 gather 可能失败。

可以使用 return_exceptions=True：

```python
results = await asyncio.gather(
    task_a(),
    task_b(),
    return_exceptions=True,
)

for result in results:
    if isinstance(result, Exception):
        print(f"某个工具失败：{result}")
```

生产 Agent 不应该让一个非关键工具失败就丢掉所有结果。可以让每个工具都返回自己的 ToolMessage，把成功和失败分别交给模型。

## 十四、并发数量不能无限增加

如果模型一次返回 100 个工具调用，直接全部并发可能造成：

- API 限流
- 数据库连接耗尽
- 线程数量过多
- 内存占用增加
- 供应商封禁请求

可以使用 Semaphore 限制并发数：

```python
semaphore = asyncio.Semaphore(5)


async def limited_call(tool_call):
    async with semaphore:
        return await invoke_tool_call(tool_call)
```

这表示同时最多执行 5 个工具。

还应该设置：

- 每个工具超时
- 单次 Agent 最大工具数
- 单个用户的并发配额
- 供应商 API 限流
- 失败重试上限

## 十五、异步不等于多线程

这几个概念容易混淆。

### 异步

一个线程中的事件循环切换多个等待中的任务，适合 I/O。

### 多线程

多个线程执行任务，适合把阻塞函数放到后台，或者处理部分并行任务。

### 多进程

多个进程使用多个 CPU 核心，适合 CPU 密集型任务。

本课的工具主要模拟 I/O 等待，因此使用 async 和 gather。

如果工具执行的是大量图片处理、复杂计算或模型推理，单纯 async 不一定能提升速度，需要考虑线程、进程或专门的任务队列。

## 十六、常见问题

### 1. 为什么用了 async 还是很慢

可能原因：

- 工具内部仍然阻塞事件循环
- 实际上没有使用 gather
- 工具之间存在依赖
- 外部 API 本身很慢
- 并发被供应商限流
- 模型调用占用了大部分时间

### 2. 为什么不能所有工具都并发

因为有些操作有顺序依赖，或者会修改同一份数据。

### 3. await 和 async 是什么关系

async 定义异步函数，await 等待异步结果：

```python
async def load_data():
    result = await fetch_data()
    return result
```

### 4. gather 返回结果的顺序是什么

通常按照传入任务的顺序返回，不一定按照实际完成顺序返回。

### 5. 同步工具能不能使用 ainvoke

可以。LangChain 的 BaseTool 提供了 ainvoke 入口，具体执行方式取决于工具实现。生产环境最好优先使用真正的异步客户端。

## 十七、本课小练习

### 练习 1：增加第三个工具

增加一个模拟 0.4 秒延迟的用户资料查询工具，观察三个工具并发执行是否仍然约 0.4 秒。

### 练习 2：改成串行执行

把 gather 改成 for 循环逐个 await，比较总耗时。

### 练习 3：限制并发数量

使用 Semaphore 设置最多同时执行 2 个工具。

### 练习 4：制造一个工具异常

让其中一个工具抛出异常，分别测试默认 gather 和 return_exceptions=True 的差异。

## 十八、总结

本课的核心代码是：

```python
tool_messages = await asyncio.gather(
    *(
        invoke_tool_call(tool_call)
        for tool_call in last_message.tool_calls
    )
)
```

核心 API：

- ainvoke：异步调用模型或工具
- astream：异步流式运行图
- async：定义异步函数
- await：等待异步结果
- asyncio.gather：并发等待多个任务
- Semaphore：限制并发数量

第 23 步让工具失败后可以重试，第 24 步让执行过程可以观察，第 25 步让互不依赖的工具可以并发执行。

下一步可以把这些能力组合起来，学习一个更接近生产环境的 Agent：带超时、重试、并发限制、人工确认和完整执行日志。

