---
slug: /langchain/lesson-26-tool-controls
title: "LangChain入门: 26 给 Agent 工具加上超时、取消和并发限制"
date: 2026-12-01
authors: peterlee
tags: [LangChain, LangGraph, AI, Agent, Async, 工程实践]
keywords: [LangChain入门, Agent超时, asyncio.wait_for, Semaphore, 并发限制, 工具取消]
description: "从零理解 Agent 工具为什么需要超时、取消和并发上限，并用 asyncio.wait_for 与 Semaphore 写出可运行的保护代码。"
---

第 25 步我们学会了并发执行多个工具。

<!-- truncate -->

对应代码：[lesson_26_tool_controls.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_26_tool_controls.py)。

但是，并发只是“让多个任务一起开始”。一个真正能上线的 Agent 还要回答三个问题：

1. 某个工具一直不返回怎么办？
2. 用户已经取消请求，工具还要继续跑吗？
3. 一次来了 100 个工具调用，会不会把上游服务打爆？

第 26 步就解决这三个问题：

- 用 asyncio.wait_for 设置超时；
- 用取消机制停止不再需要的任务；
- 用 asyncio.Semaphore 限制同时执行的任务数；
- 把错误转换为 ToolMessage，让 Agent 有机会继续工作。

## 一、为什么工具不能无限等待

假设 Agent 调用了天气服务：

```python
result = await weather_api()
```

如果天气服务网络故障，这个调用可能一直等下去。

结果可能是：

- HTTP 请求占用连接；
- 用户界面一直转圈；
- 一个请求长期占用服务器协程；
- 大量请求堆积，最终拖垮自己的服务。

所以外部工具通常都需要一个明确的时间预算：

```text
天气服务最多等待 0.5 秒
超过 0.5 秒就结束本次等待
把“超时”作为一种普通错误交给 Agent
```

## 二、用 wait_for 设置超时

最小示例：

```python
import asyncio

async def slow_task():
    await asyncio.sleep(1)
    return "完成"

async def main():
    try:
        result = await asyncio.wait_for(
            slow_task(),
            timeout=0.5,
        )
        print(result)
    except TimeoutError:
        print("任务超时")
```

slow_task 需要 1 秒，但 wait_for 只允许等待 0.5 秒，所以程序会抛出 TimeoutError。

要注意：超时首先表示客户端不再等待这个结果。如果底层 HTTP 客户端支持取消，应该把取消继续传递给底层请求；如果不支持，也要通过连接池和服务端超时一起保护系统。

## 三、用 Semaphore 限制并发

Semaphore 可以理解成一个只有固定数量“入场名额”的门：

```python
semaphore = asyncio.Semaphore(2)

async def call_tool():
    async with semaphore:
        return await real_tool()
```

上面的代码最多允许两个 call_tool 同时进入。第三个任务必须等待前面的任务离开。

完整逻辑可以写成：

```python
async def invoke_with_limit(tool_call, semaphore):
    async with semaphore:
        return await asyncio.wait_for(
            selected_tool.ainvoke(tool_call["args"]),
            timeout=0.5,
        )
```

这里有两层保护：

- Semaphore 保护并发数量；
- wait_for 保护单个调用的最长等待时间。

## 四、把工具错误返回给模型

在 Agent 中，不建议所有工具异常都直接让整个程序崩溃。更适合的做法是把异常变成工具消息：

```python
try:
    result = await asyncio.wait_for(
        selected_tool.ainvoke(args),
        timeout=0.5,
    )
except TimeoutError:
    result = "工具超时，请稍后重试或换一个数据源。"

return ToolMessage(
    content=str(result),
    tool_call_id=tool_call_id,
    name=tool_name,
)
```

模型看到的上下文大致是：

```text
用户：查询北京天气
工具：天气服务超时，请稍后重试或换一个数据源
```

于是模型可以告诉用户暂时无法查询、改用其他工具，或者先回答不依赖天气的部分。这比返回一大段 Python traceback 更适合 Agent。

## 五、第 26 步的关键代码

项目文件是：

```text
lessons/lesson_26_tool_controls.py
```

工具定义：

```python
@tool
async def controlled_weather(
    city: str,
    delay_seconds: float = 0.2,
) -> str:
    """查询天气，delay_seconds 用来模拟上游服务耗时。"""

    await asyncio.sleep(delay_seconds)
    return f"{city}：晴，12 到 24 摄氏度。"
```

统一控制工具：

```python
async def invoke_with_controls(tool_call, semaphore):
    tool_name = str(tool_call["name"])
    selected_tool = TOOL_MAP.get(tool_name)

    try:
        async with semaphore:
            result = await asyncio.wait_for(
                selected_tool.ainvoke(tool_call.get("args", {})),
                timeout=TOOL_TIMEOUT_SECONDS,
            )
    except TimeoutError:
        result = f"工具 {tool_name} 超时，请稍后重试。"
    except asyncio.CancelledError:
        result = f"工具 {tool_name} 已被取消。"

    return ToolMessage(
        content=str(result),
        tool_call_id=str(tool_call["id"]),
        name=tool_name,
    )
```

并发执行时，每个工具都经过同一个控制函数：

```python
results = await asyncio.gather(
    *(
        invoke_with_controls(tool_call, semaphore)
        for tool_call in last_message.tool_calls
    )
)
```

这样模型可以一次提出多个工具调用，而程序仍然掌握执行权。

## 六、取消和超时有什么区别

它们经常一起出现，但含义不同：

| 机制 | 谁触发 | 含义 |
| --- | --- | --- |
| 超时 | 程序自动触发 | 等待时间超过预算 |
| 取消 | 用户、上层任务或系统触发 | 这个任务已经不需要继续 |
| 并发限制 | 调度器控制 | 同时运行的任务不能超过上限 |

取消通常表现为 asyncio.CancelledError：

```python
task = asyncio.create_task(slow_task())
task.cancel()

try:
    await task
except asyncio.CancelledError:
    print("任务已经取消")
```

清理资源时，不要吞掉取消信号。实际项目里应该在 finally 中关闭连接、释放锁和删除临时资源。

## 七、如何运行

```bash
uv run python main.py --step 26 \
  --question "同时查询北京天气和我的 LangChain 学习进度"
```

也可以直接观察确定性的控制演示：

```text
控制演示结果: 北京：晴，12 到 24 摄氏度。
控制演示结果: 工具 controlled_learning_progress 超时...
```

## 八、什么时候应该设置多长超时

不要所有工具都使用同一个时间：

- 本地缓存：几十毫秒；
- 普通数据库查询：几百毫秒到几秒；
- 搜索服务：几秒；
- 长任务：不要一直占用请求，应该改成异步任务加任务 ID。

推荐把超时写成配置，而不是散落在代码里：

```python
TOOL_TIMEOUTS = {
    "controlled_weather": 0.5,
    "search_documents": 3.0,
    "generate_report": 30.0,
}
```

## 九、本步小结

这一阶段的重点不是某个 API，而是 Agent 的工程边界：

```text
工具调用
  → 限制并发
  → 设置超时
  → 响应取消
  → 把错误转换成模型能理解的消息
```

只要工具访问了网络、数据库、文件或第三方服务，就应该认真考虑这四层保护。

