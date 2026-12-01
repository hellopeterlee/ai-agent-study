---
slug: /langchain/lesson-31-mcp-tools
title: "LangChain入门: 31 用 MCP 接入外部工具"
date: 2026-12-01
authors: peterlee
tags: [LangChain, LangGraph, MCP, AI, Agent, 工具协议]
keywords: [LangChain入门, MCP, MultiServerMCPClient, stdio, 外部工具, Model Context Protocol]
description: "从零理解 MCP 的工具发现和调用，用本地 stdio MCP 服务接入 LangGraph Agent。"
---

前面我们把工具直接写在 Python 文件里。这样简单，但工具和 Agent 在同一个项目中。

<!-- truncate -->

对应代码：[lesson_31_mcp_tools.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_31_mcp_tools.py)。

如果工具属于另一个团队，或者希望被多个 AI 应用复用，就需要一个标准连接方式。

第 31 步学习 MCP，也就是 Model Context Protocol：

- MCP 服务端暴露工具；
- MCP 客户端发现工具；
- LangChain 适配器把 MCP 工具转换成 LangChain Tool；
- Agent 像使用普通工具一样调用它。

## 一、MCP 解决什么问题

没有 MCP 时，每个 Agent 都要自己写一套连接数据库、读取文件、调用企业系统和定义工具 Schema 的代码。

有了 MCP，可以把工具服务和模型应用分开：

```text
LangGraph Agent
      ↓ MCP Client
MCP Server
      ↓
数据库、文件、企业 API
```

Agent 不需要知道工具内部到底是数据库还是 HTTP 接口，只需要知道工具名字、描述、参数结构和返回结果。

## 二、MCP 的三个常见概念

### Tools

可以被模型调用的函数，例如查询课程、搜索订单。

### Resources

可以被应用读取的资源，例如文档、文件或数据库内容。

### Prompts

服务端提供的可复用提示模板。

本课先学习最容易理解的 Tools。

## 三、安装依赖

项目加入：

```bash
uv add mcp langchain-mcp-adapters
```

其中 mcp 提供 MCP Python SDK，langchain-mcp-adapters 把 MCP 能力转换成 LangChain 可用对象。

## 四、写一个 MCP 服务端

本课文件既可以作为客户端入口，也可以用 --server 参数启动服务端。

```python
from mcp.server.fastmcp import FastMCP

mcp_server = FastMCP("lesson-31-course-server")

@mcp_server.tool()
def lookup_course(topic: str) -> str:
    courses = {
        "LangChain": "LangChain 负责模型、Prompt、工具和检索。",
        "LangGraph": "LangGraph 用节点、边和状态编排 Agent。",
        "MCP": "MCP 是连接模型应用与外部工具的开放协议。",
    }
    return courses.get(topic, "课程目录中没有这个主题")
```

启动 stdio 服务：

```python
mcp_server.run(transport="stdio")
```

stdio 表示客户端启动一个子进程，通过标准输入输出传输协议消息。

## 五、用 MultiServerMCPClient 发现工具

```python
client = MultiServerMCPClient(
    {
        "course": {
            "command": sys.executable,
            "args": [server_file, "--server"],
            "transport": "stdio",
            "cwd": str(PROJECT_ROOT),
        }
    }
)

tools = await client.get_tools()
print([tool.name for tool in tools])
```

输出类似：

```text
["lookup_course"]
```

最关键的变化是：工具列表不是手工写死的，而是从 MCP 服务端发现的。

## 六、MCP 工具的返回值

调用 MCP 工具时，适配器可能返回结构化内容：

```python
result = await tools[0].ainvoke({"topic": "LangGraph"})
print(result)
```

结果可能是：

```python
[
    {
        "type": "text",
        "text": "LangGraph 用节点、边和状态编排有循环的 Agent 工作流。",
    }
]
```

不要假设所有外部工具都只返回普通字符串。生产代码应该根据 content type 处理文本、图片、资源链接或错误。

## 七、交给 LangGraph Agent

工具发现后，使用方式和普通 LangChain 工具很接近：

```python
model_with_tools = model.bind_tools(tools)

graph.add_node("agent", call_model)
graph.add_node("tools", ToolNode(tools))
graph.add_conditional_edges("agent", tools_condition)
graph.add_edge("tools", "agent")
```

模型提出工具调用后，ToolNode 执行 MCP 工具，再把结果放回消息列表，继续下一轮模型调用。

## 八、为什么本课使用本地 stdio

学习时本地 stdio 有几个好处：

- 不需要额外启动服务器；
- 不需要配置域名和 HTTPS；
- 不需要数据库；
- 每次运行都能得到相同的演示环境；
- 能清楚看到客户端和服务端的边界。

远程 MCP 服务还需要认真处理认证、超时、权限、审计和网络隔离。

## 九、MCP 和普通 Tool 的关系

```text
普通 @tool
  → 工具定义和执行代码在当前 Python 进程

MCP Tool
  → 工具定义来自外部 MCP Server
  → 客户端适配成 LangChain Tool
  → Agent 的调用方式基本不变
```

MCP 不是替代 LangChain Tool，而是提供了一种跨应用、跨语言的工具连接方式。

## 十、如何运行

```bash
uv run python main.py --step 31 \
  --question "请使用课程目录工具查询 LangGraph"
```

你会看到 MCP 发现的工具名、Agent 工具调用、MCP 工具返回的结构化内容和最终回答。

## 十一、本步小结

第 31 步完成了一个重要的边界变化：

```text
本地函数
  → 独立工具服务
  → MCP 协议发现
  → LangChain 适配
  → LangGraph Agent 调用
```

当你要让多个 AI 应用共享企业工具时，MCP 会是非常值得掌握的基础能力。

