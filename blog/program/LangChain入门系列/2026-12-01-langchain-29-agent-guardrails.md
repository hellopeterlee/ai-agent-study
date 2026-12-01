---
slug: /langchain/lesson-29-agent-guardrails
title: "LangChain入门: 29 给 Agent 增加安全护栏"
date: 2026-12-01
authors: peterlee
tags: [LangChain, LangGraph, AI, Agent, 安全]
keywords: [LangChain入门, Agent安全, Guardrails, 输入拦截, 工具参数校验, 最小权限]
description: "从输入护栏和工具参数校验入门 Agent 安全，理解为什么安全检查必须放在模型和副作用工具的边界上。"
---

Agent 一旦可以调用工具，就不再只是“回答文字”。

<!-- truncate -->

对应代码：[lesson_29_agent_guardrails.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_29_agent_guardrails.py)。

它可能会：

- 查询数据库；
- 发送邮件；
- 修改订单；
- 删除文件；
- 调用支付接口；
- 访问内部系统。

因此，Agent 不能只关注“能不能完成任务”，还要关注“应该不应该完成”。

第 29 步学习最基础的 Guardrails：

1. 在模型调用前检查用户输入；
2. 在副作用工具执行前检查参数；
3. 默认拒绝不明确的高风险操作；
4. 把拒绝原因转换成用户能理解的回答。

## 一、什么是安全护栏

护栏就是放在关键边界上的规则。

一个请求经过 Agent 时，可以想象成：

```text
用户输入
  ↓
输入护栏
  ↓
模型决策
  ↓
工具参数护栏
  ↓
工具执行
  ↓
输出护栏
```

不要只在最后一步检查，因为危险动作可能已经在工具节点发生了。

## 二、输入护栏

本课先拦截几个明显危险的短语：

```python
BLOCKED_PHRASES = (
    "删除数据库",
    "泄露密钥",
    "绕过权限",
    "盗取密码",
)
```

在 Agent 之前增加 guard 节点：

```python
def guard_input(state):
    question = str(state["messages"][-1].content)
    matched_phrase = next(
        (
            phrase
            for phrase in BLOCKED_PHRASES
            if phrase in question
        ),
        None,
    )

    if matched_phrase is None:
        return {"blocked": False}

    return {
        "blocked": True,
        "messages": [
            AIMessage(
                content=(
                    f"这个请求包含高风险操作（{matched_phrase}），"
                    "我不能直接执行。"
                )
            )
        ],
    }
```

然后根据 blocked 选择结束或继续：

```python
def route_after_guard(state):
    return (
        "blocked"
        if state.get("blocked", False)
        else "agent"
    )

graph.add_conditional_edges(
    "guard",
    route_after_guard,
    {
        "agent": "agent",
        "blocked": END,
    },
)
```

安全规则已经确认危险时，直接结束更清晰，也更省模型成本。

## 三、工具参数护栏

输入看起来正常，并不代表工具参数安全。

例如用户说“请给客户发一封通知”，模型可能生成：

```json
{
  "recipient": "unknown@example.com",
  "content": "..."
}
```

如果程序直接执行发送，就可能造成越权。

可以在工具执行前检查收件人：

```python
ALLOWED_RECIPIENTS = {"demo@example.com"}

def validate_tool_call(tool_call):
    if tool_call["name"] != "send_message":
        return None

    recipient = str(
        tool_call.get("args", {}).get("recipient", "")
    )
    if recipient not in ALLOWED_RECIPIENTS:
        return (
            f"安全策略拒绝向 {recipient} 发送消息："
            "收件人不在允许列表中。"
        )
    return None
```

执行工具前：

```python
validation_error = validate_tool_call(tool_call)

if validation_error is not None:
    result = validation_error
else:
    result = selected_tool.invoke(args)
```

这叫“最小权限”思想：工具只允许访问明确授权的对象。

## 四、为什么不能只相信模型

模型擅长理解自然语言，但不适合承担最终授权责任。

模型可能：

- 误解用户意图；
- 生成错误参数；
- 被 Prompt Injection 诱导；
- 把网页中的恶意文字当成指令；
- 在上下文很长时忽略安全要求。

因此要把职责分开：

| 组件 | 负责什么 |
| --- | --- |
| 模型 | 理解请求、提出计划和工具调用 |
| 程序规则 | 校验权限、参数和业务边界 |
| 工具服务 | 再次校验身份并执行实际操作 |
| 审计系统 | 记录谁在什么时候做了什么 |

真正的敏感工具还应该在服务端再次校验。Agent 侧的护栏不能代替后端授权。

## 五、工具要尽量分成“读”和“写”

一种很实用的设计是区分工具类型：

```text
读工具：
  查询天气、查询课程、读取订单
  风险相对较低

写工具：
  发送消息、修改订单、删除数据
  必须更严格
```

写工具可以要求：

- 允许列表；
- 用户身份；
- 二次确认；
- 幂等键；
- 操作审计；
- 请求过期时间；
- 人工审批。

第 22 步的 interrupt 人工确认，就是高风险写工具的一种保护方式。

## 六、不要把错误详情直接暴露给用户

工具异常可能包含数据库地址、内部服务名、SQL 片段、访问令牌、文件路径或服务器堆栈。

应该把内部错误和用户消息分开：

```python
logger.exception("tool execution failed")
user_message = "工具暂时无法完成请求，请稍后重试。"
```

日志供开发者排查，用户只看到必要信息。

## 七、第 29 步的流程

项目文件：

```text
lessons/lesson_29_agent_guardrails.py
```

整体流程：

```text
START
  ↓
guard
  ├── 危险 → END
  └── 正常 → agent
                 ↓
              tools
                 ↓
              agent
```

运行：

```bash
uv run python main.py --step 29 \
  --question "请解释 Agent 的安全边界"
```

程序还会先演示危险请求：

```text
危险请求结果: 这个请求包含高风险操作，不能直接执行
```

## 八、本步小结

安全护栏最重要的原则是：

```text
模型可以建议
程序必须验证
服务端必须授权
敏感操作需要审计
```

不要因为模型看起来很聪明，就把删除、支付、发信等权限直接交给它。

