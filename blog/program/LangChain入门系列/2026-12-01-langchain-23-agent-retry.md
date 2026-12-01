---
slug: /langchain/lesson-23-agent-retry
title: "LangChain入门: 23 Agent 工具错误与重试"
date: 2026-12-01
authors: peterlee
tags: [LangChain, LangGraph, AI, Agent, ErrorHandling]
keywords: [LangChain入门, Agent 重试, ToolNode, handle_tool_errors, Retry, 超时]
description: "从零理解 Agent 工具调用失败后的错误处理、重试上限、失败降级和超时设计。"
---

第 22 步，我们给高风险工具增加了人工确认。

<!-- truncate -->

对应代码：[lesson_23_agent_retry.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_23_agent_retry.py)。

但是，工具不一定每次都能成功：

- 远程接口暂时不可用
- 网络连接超时
- 参数格式不正确
- 第三方服务返回错误
- 数据库暂时无法连接
- 服务达到了限流阈值

如果工具失败后直接让整个 Agent 崩溃，用户只能看到一段技术异常。

第 23 步学习如何处理工具错误：

```text
模型提出工具调用
  ↓
工具执行失败
  ↓
判断错误是否可以重试
  ├─ 可以：再次执行，最多 N 次
  └─ 不可以：返回可理解的错误
  ↓
Agent 根据工具结果回答用户
```

本课会模拟一个“第一次失败、第二次成功”的课程服务，观察 Agent 如何自动恢复。

## 一、为什么工具会失败

先看一个普通工具：

```python
@tool
def query_course_service(topic: str) -> str:
    """查询课程服务。"""

    return call_remote_api(topic)
```

真实的 call_remote_api 可能遇到很多异常。

### 临时错误

临时错误过一会儿可能自动恢复：

- 网络短暂断开
- 服务返回 502
- 数据库连接池暂时耗尽
- 接口限流
- 上游服务正在发布

这类错误通常适合重试。

### 永久错误

永久错误即使重试也不会成功：

- 参数格式错误
- 用户没有权限
- 资源不存在
- 工具名称错误
- 业务状态不允许操作

这类错误应该尽快返回，不应该无意义地重复调用。

所以，重试之前要先问：

> 这是暂时失败，还是确定失败？

## 二、最简单的失败处理方式

不做任何处理时：

```python
result = tool.invoke(args)
```

工具一抛异常，整个图可能直接中断。

最简单的处理是捕获异常：

```python
try:
    result = tool.invoke(args)
except RuntimeError as exc:
    result = f"工具执行失败：{exc}"
```

然后把错误包装成 ToolMessage：

```python
ToolMessage(
    content=result,
    tool_call_id=tool_call_id,
    name=tool_name,
)
```

这样模型可以看到：

```text
工具返回：工具执行失败：上游服务暂时不可用
```

然后模型可以告诉用户暂时无法查询，而不是让程序直接崩溃。

## 三、ToolNode 的 handle_tool_errors

LangGraph 的 ToolNode 提供了 handle_tool_errors 参数：

```python
from langgraph.prebuilt import ToolNode

tool_node = ToolNode(
    tools,
    handle_tool_errors=True,
)
```

开启后，ToolNode 会捕获工具异常，并生成 ToolMessage。

也可以提供固定的错误提示：

```python
tool_node = ToolNode(
    tools,
    handle_tool_errors="工具执行失败，请稍后再试。",
)
```

或者使用函数生成错误消息：

```python
def format_tool_error(error: Exception) -> str:
    return f"工具暂时不可用：{error}"


tool_node = ToolNode(
    tools,
    handle_tool_errors=format_tool_error,
)
```

它解决的是：

> 工具抛错以后，如何把异常转换成模型能理解的 ToolMessage。

但它不一定解决：

> 失败以后是否应该再执行一次？

如果需要控制重试次数，就要在工具执行层增加重试逻辑。

## 四、为什么本课使用显式重试包装器

本课写了一个 execute_tool_with_retry 函数：

```python
def execute_tool_with_retry(
    tool_call: dict[str, Any],
    max_attempts: int = 3,
):
    ...
```

它负责：

1. 根据工具名称找到工具
2. 尝试执行工具
3. 捕获明确的可重试异常
4. 记录当前是第几次尝试
5. 未超过上限时继续重试
6. 超过上限后返回错误 ToolMessage

完整结构如下：

```text
execute_tool_with_retry
  ↓
第 1 次执行
  ├─ 成功：返回结果
  └─ 失败：继续
第 2 次执行
  ├─ 成功：返回结果
  └─ 失败：继续
第 3 次执行
  ├─ 成功：返回结果
  └─ 失败：返回最终错误
```

## 五、模拟一个会失败一次的工具

为了不依赖真实网络，本课使用计数字典模拟服务：

```python
_SERVICE_ATTEMPTS: dict[str, int] = {}


@tool
def query_course_service(topic: str) -> str:
    """查询课程服务。retry-demo 会模拟第一次请求失败、第二次成功。"""

    attempt = _SERVICE_ATTEMPTS.get(topic, 0) + 1
    _SERVICE_ATTEMPTS[topic] = attempt
    print(f"query_course_service 实际执行次数: {attempt}")

    if topic == "retry-demo" and attempt == 1:
        raise RuntimeError("模拟上游课程服务临时不可用")

    return f"课程服务返回：{topic} 当前可以正常查询。"
```

当 topic 是 retry-demo 时：

```text
第 1 次：抛出 RuntimeError
第 2 次：正常返回结果
```

这相当于模拟了真实服务偶发失败的情况。

生产代码中不会使用全局计数字典，而是通过真实的 HTTP、数据库或 SDK 调用来产生结果。

## 六、执行单个工具并重试

本课使用工具白名单：

```python
AGENT_TOOLS = [*TOOLS, query_course_service]
TOOL_MAP = {item.name: item for item in AGENT_TOOLS}
```

根据模型的 tool_call 找到工具：

```python
tool_name = tool_call["name"]
selected_tool = TOOL_MAP.get(tool_name)
```

如果工具不存在，直接返回错误消息：

```python
if selected_tool is None:
    return ToolMessage(
        content=f"工具 {tool_name} 不存在。",
        tool_call_id=str(tool_call["id"]),
        name=tool_name,
    )
```

这样模型提出一个未知工具时，程序不会因为 KeyError 崩溃。

接下来执行重试循环：

```python
for attempt in range(1, max_attempts + 1):
    try:
        result = selected_tool.invoke(tool_call["args"])
        return ToolMessage(
            content=str(result),
            tool_call_id=str(tool_call["id"]),
            name=tool_name,
        )
    except (RuntimeError, ValueError, TimeoutError) as exc:
        print(f"工具 {tool_name} 第 {attempt} 次失败: {exc}")
```

这里没有直接捕获所有 Exception，而是只捕获明确的异常类型：

- RuntimeError：模拟上游服务异常
- ValueError：参数值不合法
- TimeoutError：请求超时

错误类型越明确，重试策略越容易控制。

## 七、重试次数不能无限增加

如果没有上限：

```python
while True:
    try:
        return call_tool()
    except RuntimeError:
        continue
```

工具永久失败时，Agent 会一直调用，造成：

- 请求一直不返回
- API 成本不断增加
- 上游服务压力更大
- 用户无法得到结果
- 程序线程被长期占用

所以必须设置最大次数：

```python
max_attempts = 3
```

第 1 次失败后可以重试，第 2 次失败后还可以再试，第 3 次仍失败就停止。

通常重试次数不会太大，常见范围是 2 到 5 次，具体要结合接口耗时和业务重要性决定。

## 八、失败后返回什么

达到最大次数以后，不要继续抛出未处理异常，可以返回 ToolMessage：

```python
return ToolMessage(
    content=(
        f"工具 {tool_name} 连续失败 {max_attempts} 次，"
        f"最后一次错误：{last_error}"
    ),
    tool_call_id=str(tool_call["id"]),
    name=tool_name,
)
```

这样 Agent 仍然可以走完图：

```text
agent
  ↓
tools 执行失败
  ↓
返回错误 ToolMessage
  ↓
agent 读取错误
  ↓
向用户解释暂时无法完成
```

相比直接抛异常，这种方式更适合聊天应用。

不过，错误信息不能把内部敏感内容直接暴露给用户。生产系统可以分成两份：

```python
internal_error = repr(exc)
user_error = "课程服务暂时不可用，请稍后再试。"
```

内部日志记录详细异常，模型和用户只看到安全的错误说明。

## 九、把重试函数接入 LangGraph

工具节点需要读取最后一条 AIMessage：

```python
def execute_tools(state: MessagesState):
    last_message = state["messages"][-1]
    return {
        "messages": [
            execute_tool_with_retry(tool_call)
            for tool_call in last_message.tool_calls
        ]
    }
```

然后注册为 tools 节点：

```python
graph.add_node("agent", call_model)
graph.add_node("tools", execute_tools)
graph.add_edge(START, "agent")
graph.add_conditional_edges("agent", tools_condition)
graph.add_edge("tools", "agent")
```

图的主流程仍然是：

```text
START → agent → tools → agent → END
```

变化只是 tools 节点内部多了重试：

```text
tools
  ↓
第 1 次执行
  ↓失败
第 2 次执行
  ↓成功
返回 ToolMessage
```

## 十、完整代码

本课源码是：

```text
lessons/lesson_23_agent_retry.py
```

核心完整代码如下：

```python
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import BaseTool, tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import tools_condition

from schemas import SyncChatRequest

from .lesson_19_tool_calling import TOOLS


_SERVICE_ATTEMPTS: dict[str, int] = {}


@tool
def query_course_service(topic: str) -> str:
    """查询课程服务。retry-demo 会模拟第一次请求失败、第二次成功。"""

    attempt = _SERVICE_ATTEMPTS.get(topic, 0) + 1
    _SERVICE_ATTEMPTS[topic] = attempt
    print(f"query_course_service 实际执行次数: {attempt}")

    if topic == "retry-demo" and attempt == 1:
        raise RuntimeError("模拟上游课程服务临时不可用")
    return f"课程服务返回：{topic} 当前可以正常查询。"


AGENT_TOOLS: list[BaseTool] = [*TOOLS, query_course_service]
TOOL_MAP = {item.name: item for item in AGENT_TOOLS}


def execute_tool_with_retry(
    tool_call: dict[str, Any],
    max_attempts: int = 3,
):
    tool_name = tool_call["name"]
    selected_tool = TOOL_MAP.get(tool_name)

    if selected_tool is None:
        return ToolMessage(
            content=f"工具 {tool_name} 不存在。",
            tool_call_id=str(tool_call["id"]),
            name=tool_name,
        )

    last_error: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            result = selected_tool.invoke(tool_call["args"])
            return ToolMessage(
                content=str(result),
                tool_call_id=str(tool_call["id"]),
                name=tool_name,
            )
        except (RuntimeError, ValueError, TimeoutError) as exc:
            last_error = exc
            print(f"工具 {tool_name} 第 {attempt} 次失败: {exc}")

    return ToolMessage(
        content=(
            f"工具 {tool_name} 连续失败 {max_attempts} 次，"
            f"最后一次错误：{last_error}"
        ),
        tool_call_id=str(tool_call["id"]),
        name=tool_name,
    )
```

这里的 retry 只负责工具执行，不负责重新调用模型。

模型调用仍由 agent 节点完成，工具执行仍由 tools 节点完成，职责保持清晰。

## 十一、如何运行第 23 步

执行：

```bash
uv run python main.py --step 23 --question "请查询 retry-demo 课程服务，告诉我当前状态"
```

或者：

```bash
.venv/bin/python main.py --step 23 --question "请查询 retry-demo 课程服务，告诉我当前状态"
```

预期输出类似：

```text
=== 第 23 步：Agent 工具错误与重试 ===
query_course_service 实际执行次数: 1
工具 query_course_service 第 1 次失败：模拟上游课程服务临时不可用
query_course_service 实际执行次数: 2
Agent 最终回答：课程服务当前可以正常查询
```

这说明：

- 第一次执行确实失败
- 程序没有立刻终止
- 第二次执行成功
- Agent 能拿到成功结果并回答用户

## 十二、重试和重新调用模型不是一回事

这两个概念很容易混淆。

### 工具重试

```text
同一个工具
同一组参数
再次执行
```

适合网络抖动、临时服务错误。

### 模型重试

```text
重新调用 LLM
让模型重新决定工具和参数
```

适合模型输出格式错误、工具参数不完整等情况。

本课只重试工具，不重新调用模型。这样可以避免模型反复改变意图或重复产生副作用。

## 十三、指数退避和随机抖动

连续立即重试可能让上游服务压力更大：

```text
第 1 次失败
立即第 2 次
立即第 3 次
```

更常见的做法是指数退避：

```text
第 1 次失败 → 等 0.5 秒
第 2 次失败 → 等 1 秒
第 3 次失败 → 等 2 秒
```

还可以加入随机抖动，避免大量客户端同时重试：

```text
等待时间 = 基础退避时间 + 随机时间
```

本课为了让示例快速运行，没有加入 sleep。生产代码应该根据接口限制设置：

- 初始等待时间
- 最大等待时间
- 最大重试次数
- 是否加入随机抖动
- 哪些状态码可以重试

## 十四、超时也是一种错误

工具不能无限等待。

例如 HTTP 请求应该设置 timeout：

```python
import httpx

response = httpx.get(
    "https://example.com/api",
    timeout=5.0,
)
```

超时后可以捕获：

```python
try:
    response = httpx.get(url, timeout=5.0)
except httpx.TimeoutException as exc:
    # 根据策略重试或返回错误
    ...
```

超时设计至少要考虑：

- 连接超时
- 读取超时
- 总请求超时
- 重试后的总耗时
- 用户是否愿意等待这么久

重试 3 次并不代表可以无限等待。每次重试都应该受到总耗时限制。

## 十五、重试必须考虑幂等性

如果工具是查询，一般重试比较安全：

```text
查询天气
查询课程进度
读取订单
```

如果工具是写操作，重试可能造成重复副作用：

```text
发送消息
创建订单
扣款
转账
```

例如第一次发送消息其实已经成功，只是响应超时。程序重试一次，可能导致用户收到两条消息。

写操作需要幂等键：

```python
request_id = "order-1001-create-payment-001"
```

服务端根据 request_id 判断是否已经执行过，避免重复操作。

所以：

> 查询可以优先重试，写操作必须先设计幂等性和去重。

## 十六、常见问题

### 1. 为什么工具失败后 Agent 直接崩溃

可能原因：

- 没有捕获工具异常
- ToolNode 配置为不处理异常
- 重试后仍然抛出了异常
- 没有把错误转换成 ToolMessage
- 运行层没有捕获最终错误

先让工具失败变成结构化结果，再交给模型处理。

### 2. 是否所有异常都应该重试

不是。

参数错误、权限错误、资源不存在通常不应该重试。网络超时、临时网关错误、限流错误才可能适合重试。

### 3. 为什么不能无限重试

因为会造成：

- 请求无法结束
- 成本增加
- 上游压力增加
- 用户一直等待
- 真实写操作重复执行

必须设置 max_attempts 和总超时。

### 4. handle_tool_errors 和重试有什么区别

可以这样记：

```text
handle_tool_errors：异常如何变成 ToolMessage
retry：失败后是否再次执行
```

它们可以组合使用，但要先想清楚错误应该由 ToolNode 处理，还是由自己的包装器处理。

## 十七、本课小练习

### 练习 1：让服务失败两次

把条件改成：

```python
if topic == "retry-demo" and attempt <= 2:
    raise RuntimeError("模拟服务暂时不可用")
```

观察第三次是否成功。

### 练习 2：让服务失败三次

让工具每次都失败，观察程序是否在达到上限后返回错误 ToolMessage。

### 练习 3：增加 ValueError

当 topic 为空时抛出 ValueError，观察它是否进入重试逻辑。再思考：参数错误真的适合重试吗？

### 练习 4：增加超时

使用 httpx 调用一个接口，配置 timeout，并把 TimeoutException 转换成可重试错误。

## 十八、总结

本课的核心流程是：

```text
工具调用
  ↓
执行失败
  ↓
判断是否可重试
  ↓
未超过上限：再次执行
  ↓
超过上限：返回安全错误
  ↓
Agent 解释结果
```

重要原则：

- 只重试可能暂时恢复的错误
- 设置最大重试次数
- 设置总超时时间
- 区分内部错误和用户可见错误
- 写操作要考虑幂等性
- 不要用无限循环重试
- 让 Agent 收到结构化错误，而不是裸异常

第 22 步解决了“高风险动作先让人确认”，第 23 步解决了“工具失败以后如何恢复”。下一步可以学习工具超时、并发工具调用和 Agent 的可观测性。

