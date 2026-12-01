---
slug: /langchain/lesson-24-agent-observability
title: "LangChain入门: 24 Agent 可观测性与执行轨迹"
date: 2026-12-01
authors: peterlee
tags: [LangChain, LangGraph, AI, Agent, Observability]
keywords: [LangChain入门, Agent 可观测性, stream_mode, get_state, 执行轨迹]
description: "从零理解如何观察 LangGraph Agent 的节点执行、工具调用、状态更新和最终检查点。"
---

前面几步，我们已经完成了一个越来越完整的 Agent：

<!-- truncate -->

对应代码：[lesson_24_agent_observability.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_24_agent_observability.py)。

- 第 20 步：Agent 可以循环调用工具
- 第 21 步：Agent 可以记住多轮会话
- 第 22 步：高风险工具执行前需要人工确认
- 第 23 步：工具失败后可以重试

但系统越复杂，越需要回答一个问题：

> Agent 刚才到底做了什么？

当用户说“回答不对”时，我们希望知道：

- 模型有没有调用工具
- 调用了哪个工具
- 传入了什么参数
- 工具返回了什么
- 哪个节点失败了
- Agent 循环了几次
- 当前会话保存了哪些消息

第 24 步学习 LangGraph 的可观测性。我们会使用：

```python
graph.stream(..., stream_mode="updates")
graph.get_state(config)
```

让 Agent 的内部执行过程变得可以观察、记录和排查。

## 一、什么是可观测性

可观测性不是简单地多写几条 print。

一个系统的可观测性，通常包括：

### 日志

记录系统发生了什么：

```text
哪个用户
什么时候
调用了哪个节点
调用了哪个工具
是否成功
耗时多久
```

### 指标

记录系统整体表现：

```text
平均响应时间
工具错误率
Agent 平均循环次数
人工确认通过率
每次请求的 Token 数量
```

### 追踪

把一次请求的完整过程串起来：

```text
请求
  ├─ agent 节点
  ├─ tools 节点
  ├─ get_weather 工具
  └─ 最终回答
```

本课先学习最基础的执行轨迹：观察 LangGraph 每个节点产生了什么状态更新。

## 二、为什么 Agent 特别需要观测

普通链通常是直线：

```text
Prompt → Model → Parser
```

出现问题时，排查范围比较小。

Agent 则可能是循环和分支：

```text
agent
  ├─ 直接回答
  ├─ tools
  │    ├─ get_weather
  │    └─ lookup_learning_progress
  ├─ 人工确认
  └─ 重试
```

如果没有执行记录，你很难判断：

- 模型为什么选择这个工具
- 工具参数是谁生成的
- 工具结果有没有返回给模型
- 是工具错了，还是模型理解错了
- 是人工拒绝，还是程序异常
- 是重试成功，还是第一次就成功

所以 Agent 开发时，观测能力几乎和业务逻辑同样重要。

## 三、LangGraph 的节点更新

第 20 步中，我们使用过：

```python
graph.stream(
    input_data,
    config,
    stream_mode="values",
)
```

values 模式返回每一步执行后的完整状态。

第 24 步改用 updates：

```python
graph.stream(
    input_data,
    config,
    stream_mode="updates",
)
```

updates 模式只返回本次节点产生的更新。

例如，Agent 图执行时可能收到：

```python
{
    "agent": {
        "messages": [
            AIMessage(...)
        ]
    }
}
```

然后收到：

```python
{
    "tools": {
        "messages": [
            ToolMessage(...),
            ToolMessage(...)
        ]
    }
}
```

最后再次收到：

```python
{
    "agent": {
        "messages": [
            AIMessage(...)
        ]
    }
}
```

它正好对应：

```text
agent → tools → agent
```

## 四、values 和 updates 的区别

这两个模式很容易混淆。

### values：每次返回完整状态

```python
for state in graph.stream(..., stream_mode="values"):
    print(state)
```

适合：

- 学习状态如何累积
- 调试完整消息列表
- 查看当前所有状态字段

如果消息越来越多，values 每次都会返回完整列表。

### updates：每次只返回节点更新

```python
for update in graph.stream(..., stream_mode="updates"):
    print(update)
```

适合：

- 打印节点执行轨迹
- 记录增量日志
- 实时展示哪个节点刚刚完成
- 减少重复输出

可以这样记：

```text
values = 现在完整状态是什么
updates = 刚刚发生了什么变化
```

## 五、读取节点名称

updates 的外层键通常就是节点名称：

```python
for update in graph.stream(
    input_data,
    config,
    stream_mode="updates",
):
    for node_name, node_update in update.items():
        print(f"节点更新：{node_name}")
```

本课中可能看到：

```text
节点更新：agent
节点更新：tools
节点更新：agent
```

第一个 agent：

- 读取用户问题
- 调用模型
- 产生工具调用请求

tools：

- 执行工具
- 产生 ToolMessage

第二个 agent：

- 读取工具结果
- 生成最终回答

这比只打印最终答案更容易理解 Agent 的内部过程。

## 六、读取 AIMessage 中的工具调用

节点更新里的消息可能是 AIMessage：

```python
from langchain_core.messages import AIMessage

if isinstance(message, AIMessage) and message.tool_calls:
    print(message.tool_calls)
```

工具调用通常包含：

```python
{
    "name": "get_weather",
    "args": {
        "city": "北京"
    },
    "id": "call_123",
    "type": "tool_call",
}
```

可观测日志应该记录：

- 工具名称
- 参数
- 调用 ID
- 所属 thread_id
- 开始时间
- 结束时间
- 执行结果
- 错误信息

但参数可能包含密码、身份证号或内部数据，不能不加处理地写入日志。

## 七、读取 ToolMessage 中的工具结果

工具节点通常产生 ToolMessage：

```python
from langchain_core.messages import ToolMessage

if isinstance(message, ToolMessage):
    print(message.content)
```

例如：

```text
工具返回：晴，12 到 24 摄氏度，空气质量良好。
```

这一步可以帮助我们确认：

- 工具是否真的执行了
- 工具结果是否为空
- 工具是否返回了错误
- 模型下一步拿到的内容是什么

如果模型最终回答明显不对，就可以先对比 ToolMessage，判断问题来自工具还是模型。

## 八、查看最终 Checkpointer 状态

执行结束后，可以使用 get_state：

```python
snapshot = graph.get_state(config)
```

查看消息：

```python
messages = snapshot.values.get("messages", [])

print(f"检查点消息总数：{len(messages)}")
```

查看图是否还有下一步：

```python
print(snapshot.next)
```

如果图已经结束，通常会看到空元组：

```python
()
```

如果图处于暂停状态，或者还有后续节点，next 可能包含节点名称。

例如：

```text
("tools",)
```

表示图可能还要继续执行 tools 节点。

## 九、完整代码

本课源码是：

```text
lessons/lesson_24_agent_observability.py
```

完整代码如下：

```python
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from schemas import SyncChatRequest

from .lesson_20_langgraph_agent import build_agent_graph


def print_node_update(node_name: str, node_update: Any) -> None:
    print(f"节点更新: {node_name}")
    if not isinstance(node_update, dict):
        print(f"更新内容: {node_update}")
        return

    print(f"更新字段: {list(node_update)}")
    for message in node_update.get("messages", []):
        if isinstance(message, AIMessage) and message.tool_calls:
            print(f"Agent 工具调用: {message.tool_calls}")
        elif isinstance(message, ToolMessage):
            print(f"工具返回: {message.content}")
        elif getattr(message, "content", None):
            print(f"模型内容: {message.content}")


def run(model: Any, request: SyncChatRequest) -> None:
    graph = build_agent_graph(model)
    config = {
        "configurable": {"thread_id": "lesson-24-observability"},
        "recursion_limit": 8,
    }

    for update in graph.stream(
        {"messages": [HumanMessage(content=request.question)]},
        config,
        stream_mode="updates",
    ):
        for node_name, node_update in update.items():
            print_node_update(node_name, node_update)

    snapshot = graph.get_state(config)
    messages = snapshot.values.get("messages", [])
    print(f"检查点消息总数: {len(messages)}")
    print(f"检查点下次节点: {snapshot.next}")
```

核心循环是：

```python
for update in graph.stream(..., stream_mode="updates"):
    for node_name, node_update in update.items():
        print_node_update(node_name, node_update)
```

外层循环读取每次图更新，内层循环读取本次更新涉及的节点。

## 十、如何运行第 24 步

执行：

```bash
uv run python main.py --step 24 --question "请查询北京的天气，并告诉我 LangChain 学到哪一步了"
```

或者：

```bash
.venv/bin/python main.py --step 24 --question "请查询北京的天气，并告诉我 LangChain 学到哪一步了"
```

预期过程：

```text
=== 第 24 步：Agent 可观测性与执行轨迹 ===

节点更新：agent
Agent 工具调用：get_weather、lookup_learning_progress

节点更新：tools
工具返回：北京天气
工具返回：学习进度

节点更新：agent
模型内容：最终回答

检查点消息总数：5
检查点下次节点：()
```

为什么消息总数可能是 5？

这次请求包含：

1. HumanMessage：用户问题
2. AIMessage：模型请求两个工具
3. ToolMessage：天气结果
4. ToolMessage：学习进度结果
5. AIMessage：最终回答

## 十一、不同 stream_mode 的用途

当前版本提供多种模式，初学阶段先记住下面几种：

### values

返回每一步的完整状态，适合学习状态变化。

### updates

返回每个节点产生的增量，适合记录节点轨迹。

### messages

关注模型生成的消息片段，适合观察流式文本和元数据。

### debug

返回更详细的调试信息，适合排查复杂图执行问题。

### checkpoints

关注 Checkpointer 保存的状态，适合分析状态持久化。

### tasks

关注任务级别的开始、结束和错误信息。

实际项目不一定要把所有模式都打开。应该根据问题选择最小的信息集合，避免日志过多。

## 十二、日志应该记录什么

一个实用的 Agent 执行日志通常包含：

```json
{
  "trace_id": "trace-001",
  "thread_id": "user-a-session-001",
  "node": "tools",
  "tool": "get_weather",
  "attempt": 1,
  "status": "success",
  "duration_ms": 128,
  "error": null
}
```

其中：

- trace_id：一次完整请求的 ID
- thread_id：会话 ID
- node：当前节点
- tool：工具名称
- attempt：第几次尝试
- status：成功、失败或暂停
- duration_ms：执行耗时
- error：错误摘要

这样后续才能统计：

- 哪个工具最慢
- 哪个工具最容易失败
- Agent 平均调用几次工具
- 哪些请求经常触发人工确认
- 哪个节点导致了整体延迟

## 十三、日志中的敏感信息

可观测性不能以泄露隐私为代价。

以下内容通常不应该直接写入日志：

- API Key
- Access Token
- 密码
- 身份证号
- 手机号
- 完整银行卡号
- 用户私密聊天内容
- 内部数据库连接字符串

可以做脱敏：

```python
def mask_phone(phone: str) -> str:
    return phone[:3] + "****" + phone[-4:]
```

也可以只记录摘要：

```python
{
    "tool": "send_message",
    "recipient": "张三",
    "content_length": 12,
    "status": "approved",
}
```

生产日志还要设置：

- 保存期限
- 访问权限
- 加密方式
- 删除策略
- 审计记录

## 十四、从 print 到结构化日志

学习阶段使用 print 很方便：

```python
print(f"工具返回: {message.content}")
```

生产项目建议使用 logging：

```python
import logging

logger = logging.getLogger(__name__)

logger.info(
    "tool_finished",
    extra={
        "tool_name": "get_weather",
        "status": "success",
    },
)
```

更大的系统可以使用：

- JSON 日志
- OpenTelemetry
- LangSmith
- Prometheus
- Grafana
- Sentry

这些工具的目标都是让执行过程可以搜索、统计和关联。

## 十五、如何定位一个 Agent 问题

假设用户说：“Agent 给出了错误天气”。

可以按下面顺序排查：

### 第一步：看 agent 的工具参数

模型是否传入了正确城市？

```text
get_weather(city="北京")
```

还是传成了：

```text
get_weather(city="上海")
```

### 第二步：看 tools 的返回值

工具返回是否正确？

```text
晴，12 到 24 摄氏度
```

### 第三步：看最后一次 agent 输入

模型有没有拿到 ToolMessage？

### 第四步：判断错误来源

- 参数错：模型决策问题
- 工具结果错：工具实现问题
- 工具结果正确但回答错：Prompt 或模型理解问题
- 没有工具结果：图连接或异常处理问题

可观测性让排查从“猜”变成“看证据”。

## 十六、常见问题

### 1. 为什么 updates 里看不到完整历史

因为 updates 只返回当前节点产生的增量。想看完整状态，使用 values 或 get_state。

### 2. 为什么一个 tools 节点有多个 ToolMessage

因为模型可能一次请求多个工具：

```text
get_weather
lookup_learning_progress
```

ToolNode 会为每个调用生成一个 ToolMessage。

### 3. 为什么 snapshot.next 是空元组

空元组通常表示图已经执行完成，没有下一个节点。

### 4. 需要把所有工具参数都写入日志吗

不需要。只记录排查问题必需的信息，并对敏感参数脱敏。

### 5. stream_mode="updates" 会改变 Agent 行为吗

不会。它主要改变调用方如何接收图执行过程，不改变节点本身的业务逻辑。

## 十七、本课小练习

### 练习 1：记录工具耗时

在工具调用前后记录时间，输出 duration_ms。

### 练习 2：记录重试次数

结合第 23 步的重试逻辑，打印每个工具的 attempt 和最终状态。

### 练习 3：故意制造错误

让工具抛出异常，观察 updates 中最后能看到什么。

### 练习 4：比较 values 和 updates

分别运行：

```python
graph.stream(input_data, config, stream_mode="values")
graph.stream(input_data, config, stream_mode="updates")
```

比较两种模式返回的数据量和结构。

## 十八、总结

本课最重要的区别是：

```text
values：完整状态
updates：增量更新
get_state：查看检查点
thread_id：定位会话
```

一个最小的 Agent 观测循环是：

```python
for update in graph.stream(
    input_data,
    config,
    stream_mode="updates",
):
    print(update)
```

Agent 从“能运行”到“可维护”，中间差的就是可观测性。

第 20 步让 Agent 能循环，第 21 步让 Agent 有记忆，第 22 步让高风险动作可控，第 23 步让工具失败可恢复，第 24 步让整个执行过程可以被看见和分析。

