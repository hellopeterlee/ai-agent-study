---
slug: /langchain/lesson-58-mcp-gateway
title: "LangChain入门: 58 生产级 MCP 工具网关"
date: 2026-12-01
authors: peterlee
tags: [LangChain, MCP, Agent, 工具治理, 权限]
keywords: [LangChain入门, MCP工具, 工具白名单, MCP Gateway, 超时, 参数校验]
description: "在 MCP 工具调用前增加白名单、参数限制、超时和错误隔离，构建生产级工具网关。"
---

MCP 解决了工具发现和调用协议问题，但不等于工具调用天然安全。

第 58 步在工具执行前增加一个 MCPToolGateway。

<!-- truncate -->

对应代码：[lesson_58_mcp_gateway.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_58_mcp_gateway.py)。

## 一、为什么不能直接调用工具

直接调用：

```text
模型 → MCP Tool
```

存在风险：

- 模型调用了不该使用的工具；
- 参数数量过多；
- 工具执行很慢；
- 工具异常传播到整个 Agent；
- 不同租户没有权限隔离。

更安全的结构：

```text
模型
  ↓
MCP Tool Gateway
  ├── 白名单
  ├── 参数限制
  ├── 超时
  └── 错误隔离
  ↓
MCP Tool
```

## 二、工具白名单

```python
gateway = MCPToolGateway(
    allowed_tools={"search_docs"}
)
```

调用未知工具时直接拒绝：

```python
if tool_name not in self.allowed_tools:
    return ToolResult(
        tool_name,
        "forbidden",
        error="工具不在白名单",
    )
```

工具权限必须由服务端判断，不能只相信模型输出。

## 三、参数限制

工具参数也需要校验。

第 58 课先演示参数数量限制：

```python
if len(arguments) > 20:
    return ToolResult(
        tool_name,
        "invalid",
        error="参数数量超限",
    )
```

生产环境还应该校验：

- 参数类型；
- 字符串长度；
- 数值范围；
- 枚举值；
- 租户 ID；
- 资源归属。

## 四、超时控制

```python
value = await asyncio.wait_for(
    handler(arguments),
    self.timeout_seconds,
)
```

工具超时后返回 timeout，不应该让整个 Agent 无限等待。

每个工具可以设置自己的超时和重试策略。

## 五、错误隔离

一个工具失败不应该让整个服务崩溃：

```python
except Exception as exc:
    return ToolResult(
        tool_name,
        "failed",
        error=type(exc).__name__,
    )
```

对外只返回安全错误信息，详细堆栈写到脱敏日志。

## 六、MCP 网关的职责边界

网关负责：

- 身份和权限；
- 工具白名单；
- 参数校验；
- 超时；
- 限流；
- 审计；
- 错误转换。

MCP Server 负责：

- 工具实现；
- 工具描述；
- 工具输入输出协议。

两者不要混在一起。

## 七、本步运行

```bash
uv run python main.py --step 58 --question "搜索 LangGraph 文档"
```

输出：

```text
工具状态: completed
```

测试中还验证了未知工具会返回 forbidden。

## 八、本步小结

MCP 让工具可以互操作。

MCP 网关让工具调用可控、可审计、可超时和可拒绝。

下一步会进一步学习 Prompt Injection、SSRF 和密钥脱敏。

