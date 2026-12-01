---
slug: /langchain/lesson-22-human-approval
title: "LangChain入门: 22 Agent 人工确认与暂停恢复"
date: 2026-12-01
authors: peterlee
tags: [LangChain, LangGraph, AI, Agent, Human-in-the-loop]
keywords: [LangChain入门, LangGraph interrupt, Command resume, Human-in-the-loop, 人工确认]
description: "从零理解如何在 LangGraph Agent 中加入人工确认，让高风险工具在执行前暂停，并在确认后恢复。"
---

第 20 步，我们让 Agent 能够循环调用工具。

<!-- truncate -->

对应代码：[lesson_22_human_approval.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_22_human_approval.py)。

第 21 步，我们让 Agent 能够记住多轮会话。

但是，Agent 仍然不能不加限制地执行所有工具。

例如下面这些操作，都可能产生真实影响：

- 发送邮件或短信
- 删除文件
- 修改数据库
- 创建订单
- 发起支付
- 发布文章
- 修改服务器配置

即使模型判断正确，也应该在真正执行前让人确认。

第 22 步学习 Human-in-the-loop，也就是“人在循环中”。我们会使用 LangGraph 的两个 API：

```python
interrupt(...)
Command(resume=...)
```

完整流程是：

```text
用户提出高风险请求
  ↓
模型提出工具调用
  ↓
程序发现这是高风险工具
  ↓
interrupt 暂停图
  ↓
人工确认
  ↓
Command(resume=...) 恢复图
  ↓
执行工具
  ↓
模型生成最终回答
```

## 一、为什么 Agent 需要人工确认

先看一个危险的流程：

```text
用户：给张三发一条“会议改到下午三点”的消息。
Agent：调用 send_message。
程序：直接发送。
```

这里的问题是，模型可能理解错：

- 收件人可能不是张三
- 消息内容可能被模型改写
- 用户可能只是询问“能不能发送”
- 发送动作可能无法撤回
- 工具可能因为参数错误产生副作用

更安全的流程是：

```text
Agent：我准备向张三发送“会议改到下午三点”
程序：暂停，等待人工确认
人工：批准
程序：真正执行 send_message
```

这叫人工介入，也可以叫人工审核、人工确认或 Human-in-the-loop。

原则很简单：

> 模型可以提出动作，但高风险动作最终由人批准。

## 二、Tool Calling 和人工确认如何配合

第 19 步的 Tool Calling 流程是：

```text
模型提出 tool_calls
  ↓
Python 执行工具
```

第 22 步在中间增加了一个判断：

```text
模型提出 tool_calls
  ↓
程序判断工具是否高风险
  ├─ 普通工具：直接执行
  └─ 高风险工具：interrupt 暂停
```

注意，人工确认不应该由模型自己模拟。

不推荐让模型这样做：

```text
模型：请问你是否确认发送？
用户：确认
模型：好的，我发送。
```

这只是对话文本，程序并没有真正暂停，模型也可能在下一次回答中绕过确认。

更可靠的做法是：

```python
decision = interrupt({
    "message": "是否允许发送消息？"
})
```

interrupt 是图执行层面的暂停，只有程序恢复图之后，后面的工具代码才会继续执行。

## 三、定义一个高风险工具

为了安全学习，本课使用一个模拟发送工具：

```python
from langchain_core.tools import tool


@tool
def send_message(recipient: str, content: str) -> str:
    """向指定收件人发送消息。这里使用返回值模拟真实发送服务。"""

    return f"模拟发送成功：已向 {recipient} 发送消息：{content}"
```

这个工具不会真的发送短信或邮件，只是返回一段模拟结果。

生产环境中，它可能会调用：

- 邮件服务
- 短信服务
- 企业微信或钉钉 API
- 内部消息系统
- 客服通知接口

正因为这些接口可能产生真实副作用，所以需要人工确认。

## 四、哪些工具需要人工确认

可以把工具大致分成三类。

### 第一类：只读工具

通常可以直接执行：

- 查询天气
- 查询课程进度
- 查询订单
- 搜索知识库
- 读取公开资料

### 第二类：可逆写操作

可以根据风险决定是否确认：

- 创建草稿
- 修改临时配置
- 添加待审核记录
- 生成未发布文章

### 第三类：不可逆或高风险操作

建议强制人工确认：

- 发送消息
- 删除数据
- 支付或转账
- 发布内容
- 修改权限
- 执行服务器命令
- 修改生产配置

不要只根据工具名称判断风险，更好的做法是为工具增加明确的风险等级：

```python
TOOL_RISK_LEVEL = {
    "get_weather": "low",
    "lookup_learning_progress": "low",
    "send_message": "high",
}
```

后续可以根据风险等级统一路由。

## 五、interrupt 做了什么

interrupt 接收一个要展示给人工的值：

```python
from langgraph.types import interrupt

decision = interrupt(
    {
        "type": "human_approval_required",
        "message": "Agent 请求发送消息，是否允许执行？",
        "tool_calls": risky_calls,
    }
)
```

第一次执行到这里时，LangGraph 会：

1. 保存当前图状态
2. 暂停当前节点
3. 把 interrupt 的内容返回给调用方
4. 等待外部程序恢复

可以把它想象成一个暂停点：

```text
执行到 interrupt
  ↓
保存现场
  ↓
程序返回“等待人工确认”
  ↓
用户点击批准或拒绝
  ↓
程序恢复图
```

interrupt 的内容应该包含人工做决定所需的信息：

- 哪个工具要执行
- 工具参数是什么
- 为什么需要确认
- 可能造成什么影响
- 批准和拒绝选项

不要只返回一句“确认吗”，否则审核人员不知道自己批准的到底是什么。

## 六、如何判断图是否被中断

调用图以后，检查返回结果中的 __interrupt__：

```python
result = graph.invoke(
    {"messages": [HumanMessage(content=question)]},
    config,
)

interrupts = result.get("__interrupt__", ())
if interrupts:
    print("Agent 暂停了")
    print(interrupts[0].value)
```

如果没有触发人工确认，__interrupt__ 通常为空。

如果触发了，可能看到：

```python
{
    "type": "human_approval_required",
    "message": "Agent 请求发送消息，是否允许执行？",
    "tool_calls": [
        {
            "name": "send_message",
            "args": {
                "recipient": "张三",
                "content": "会议改到下午三点"
            },
            "id": "call_123"
        }
    ]
}
```

Web 应用可以把这部分数据返回给前端，显示成确认卡片。

## 七、Command(resume=...) 如何恢复

人工批准后，使用 Command 恢复图：

```python
from langgraph.types import Command

resumed_result = graph.invoke(
    Command(resume={"approved": True}),
    config,
)
```

人工拒绝时：

```python
resumed_result = graph.invoke(
    Command(resume={"approved": False}),
    config,
)
```

最重要的是：恢复时必须使用同一个 config，也就是同一个 thread_id。

```python
config = {
    "configurable": {
        "thread_id": "lesson-22-approval"
    }
}

graph.invoke(first_input, config)

# 仍然使用同一个 config
graph.invoke(Command(resume={"approved": True}), config)
```

如果换了 thread_id，LangGraph 找不到原来暂停的位置，也就无法继续原来的执行。

## 八、批准和拒绝应该如何处理

工具节点可以这样处理决定：

```python
decision = interrupt(
    {
        "message": "是否允许执行 send_message？",
        "tool_calls": risky_calls,
    }
)

approved = decision is True or (
    isinstance(decision, dict)
    and decision.get("approved") is True
)

if approved:
    return tool_node.invoke(state)
```

如果拒绝，不应该让图卡死。可以返回一个 ToolMessage，把拒绝结果告诉模型：

```python
return {
    "messages": [
        ToolMessage(
            content="人工审核拒绝了这次发送消息请求。",
            tool_call_id=str(tool_call["id"]),
            name=tool_call["name"],
        )
    ]
}
```

这样模型可以向用户解释：

```text
发送消息的请求没有通过人工审核，因此没有执行发送。
```

## 九、完整代码

本课源码是：

```text
lessons/lesson_22_human_approval.py
```

核心代码如下：

```python
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import BaseTool, tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.types import Command, interrupt

from .lesson_19_tool_calling import TOOLS


@tool
def send_message(recipient: str, content: str) -> str:
    """向指定收件人发送消息。这里使用返回值模拟真实发送服务。"""

    return f"模拟发送成功：已向 {recipient} 发送消息：{content}"


AGENT_TOOLS: list[BaseTool] = [*TOOLS, send_message]


def build_approval_graph(model: Any):
    model_with_tools = model.bind_tools(AGENT_TOOLS)
    tool_node = ToolNode(AGENT_TOOLS)

    def call_model(state: MessagesState):
        response = model_with_tools.invoke(
            [
                SystemMessage(
                    content=(
                        "你是 Agent 的决策节点，不负责在聊天中向真人请求确认。"
                        "如果用户要求发送消息，必须直接调用 send_message，"
                        "人工确认由程序的 interrupt 节点负责。"
                    )
                ),
                *state["messages"],
            ]
        )
        return {"messages": [response]}

    def execute_tools_with_approval(state: MessagesState):
        last_message = state["messages"][-1]
        risky_calls = [
            tool_call
            for tool_call in last_message.tool_calls
            if tool_call["name"] == send_message.name
        ]

        if not risky_calls:
            return tool_node.invoke(state)

        decision = interrupt(
            {
                "type": "human_approval_required",
                "message": "Agent 请求发送消息，是否允许执行？",
                "tool_calls": risky_calls,
            }
        )
        approved = decision is True or (
            isinstance(decision, dict)
            and decision.get("approved") is True
        )

        if approved:
            return tool_node.invoke(state)

        return {
            "messages": [
                ToolMessage(
                    content="人工审核拒绝了这次发送消息请求。",
                    tool_call_id=str(tool_call["id"]),
                    name=tool_call["name"],
                )
                for tool_call in risky_calls
            ]
        }

    graph = StateGraph(MessagesState)
    graph.add_node("agent", call_model)
    graph.add_node("tools", execute_tools_with_approval)
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition)
    graph.add_edge("tools", "agent")
    return graph.compile(checkpointer=InMemorySaver())
```

代码结构可以理解为：

```text
agent
  ↓
execute_tools_with_approval
  ├─ 普通工具：直接执行
  ├─ 高风险工具：interrupt
  ├─ 批准：执行工具
  └─ 拒绝：返回拒绝 ToolMessage
```

## 十、为什么系统提示词要特别说明

真实测试中，模型可能把“发送前先确认”理解成：

```text
模型自己向用户提问：你确认吗？
```

这样它就不会产生 tool_calls，程序也就没有机会进入 interrupt 节点。

因此系统提示词要明确职责：

```python
"你是 Agent 的决策节点，不负责在聊天中向真人请求确认。"
"如果用户要求发送消息，必须直接调用 send_message。"
"人工确认由程序的 interrupt 节点负责。"
```

职责分工是：

```text
模型：提出工具调用
程序：判断是否需要人工确认
人工：批准或拒绝
程序：执行或拒绝工具
模型：生成最终回答
```

## 十一、如何运行第 22 步

执行：

```bash
uv run python main.py --step 22 --question "请给张三发送一条消息，内容是：会议改到下午三点，发送前先请求人工确认"
```

或者：

```bash
.venv/bin/python main.py --step 22 --question "请给张三发送一条消息，内容是：会议改到下午三点，发送前先请求人工确认"
```

你会看到类似输出：

```text
=== 第 22 步：Agent 人工确认与暂停恢复 ===
Agent 已暂停，等待确认：
{
  "type": "human_approval_required",
  "message": "Agent 请求发送消息，是否允许执行？",
  "tool_calls": [...]
}
演示环境自动批准
恢复后的 Agent 回答：模拟发送成功
```

为了让课程可以直接运行，本项目在命令行示例中自动批准：

```python
graph.invoke(Command(resume={"approved": True}), config)
```

真实 Web 应用不能自动批准，而应该：

1. 把中断内容返回前端
2. 展示收件人、消息内容和风险说明
3. 等待用户点击批准或拒绝
4. 根据用户选择构造 Command
5. 使用原 thread_id 恢复图

## 十二、真实 Web 应用的处理方式

后端第一次调用：

```python
result = graph.invoke(input_data, config)

if result.get("__interrupt__"):
    return {
        "status": "waiting_for_approval",
        "approval": result["__interrupt__"][0].value,
        "thread_id": thread_id,
    }
```

前端看到后显示：

```text
Agent 想要执行：
工具：send_message
收件人：张三
内容：会议改到下午三点

[批准] [拒绝]
```

用户点击批准后，后端恢复：

```python
result = graph.invoke(
    Command(resume={"approved": True}),
    {
        "configurable": {
            "thread_id": thread_id
        }
    },
)
```

用户点击拒绝则传入：

```python
Command(resume={"approved": False})
```

## 十三、interrupt 的重要注意事项

### 1. 必须配置 Checkpointer

暂停之后，程序需要保存现场。通常要这样编译：

```python
graph.compile(checkpointer=InMemorySaver())
```

没有 Checkpointer，就无法可靠恢复暂停的图。

### 2. 恢复时使用同一个 thread_id

暂停和恢复必须属于同一个会话：

```python
config = {
    "configurable": {
        "thread_id": "approval-session-001"
    }
}
```

### 3. interrupt 所在的节点可能会重新执行

恢复时，LangGraph 会从保存的位置继续。包含 interrupt 的节点需要设计成可重复执行，不能在 interrupt 前做不可逆副作用。

错误示例：

```python
send_money()
decision = interrupt("是否确认？")
```

如果节点重放，send_money 可能被执行多次。

正确顺序是：

```python
decision = interrupt("是否确认？")
if decision:
    send_money()
```

先暂停，恢复并确认后，再执行真实副作用。

### 4. 确认内容必须绑定工具参数

审核时展示的内容，应该就是即将执行的工具参数：

```text
收件人：张三
消息内容：会议改到下午三点
```

不能只展示“允许发送吗”，否则用户无法确认具体动作。

## 十四、安全设计建议

生产环境中，人工确认至少应该覆盖：

- 工具名称
- 工具版本
- 完整参数
- 操作影响范围
- 发起人
- 目标用户
- 风险等级
- 过期时间
- 审核人
- 审核结果
- 执行结果

另外还要防止：

- 模型伪造“用户已经同意”
- 用户修改前端参数后绕过后端校验
- 使用旧的批准结果执行新的参数
- 相同请求重复执行
- 审核链接被其他用户使用
- 中断状态长期占用资源

批准信息必须由后端验证，不能只相信浏览器传回的字段。

## 十五、本课小练习

### 练习 1：测试拒绝分支

把代码中的：

```python
Command(resume={"approved": True})
```

改成：

```python
Command(resume={"approved": False})
```

观察 Agent 是否能收到“人工审核拒绝”的 ToolMessage。

### 练习 2：增加删除工具

定义一个只返回模拟结果的 delete_record 工具，把它也加入高风险工具列表。

### 练习 3：增加风险等级

为工具增加 low、medium、high 三种等级：

```python
TOOL_RISK_LEVEL = {
    "get_weather": "low",
    "lookup_learning_progress": "low",
    "send_message": "high",
}
```

让 high 工具必须人工确认，low 工具直接执行。

## 十六、总结

这一课的核心流程是：

```text
模型提出工具调用
  ↓
程序识别高风险工具
  ↓
interrupt 暂停图
  ↓
人工批准或拒绝
  ↓
Command(resume=...) 恢复
  ↓
执行或拒绝工具
  ↓
模型生成最终回答
```

核心 API：

```python
interrupt(...)
Command(resume=...)
```

第 20 步解决了 Agent 的循环调用，第 21 步解决了 Agent 的会话记忆，第 22 步解决了 Agent 的高风险动作控制。

到这里，你已经开始接触真正的生产级 Agent 设计：模型负责决策，程序负责边界，人负责关键动作的最终确认。

