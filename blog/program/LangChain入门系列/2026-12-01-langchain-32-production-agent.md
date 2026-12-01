---
slug: /langchain/lesson-32-production-agent
title: "LangChain入门: 32 把前面知识组合成一个综合 Agent"
date: 2026-12-01
authors: peterlee
tags: [LangChain, LangGraph, AI, Agent, 生产实践, 综合项目]
keywords: [LangChain入门, 综合Agent, 生产级Agent, 超时, 安全护栏, SQLite, 流式观测]
description: "把安全护栏、异步工具控制、SQLite Checkpointer、流式节点观测组合成一个可运行的综合 Agent。"
---

前面 31 步我们已经学习了很多独立能力：

<!-- truncate -->

对应代码：[lesson_32_production_agent.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_32_production_agent.py)。

- 模型调用；
- Prompt 和 LCEL；
- RAG；
- LangGraph；
- 工具调用；
- 人工确认；
- 重试；
- 可观测性；
- 异步并发；
- 超时和并发限制；
- SQLite 持久化；
- LangSmith 评估；
- 安全护栏；
- 多 Agent；
- MCP。

第 32 步不再引入一个孤立 API，而是把关键能力组合起来，形成更接近真实项目的 Agent 骨架。

## 一、综合 Agent 应该解决什么问题

一个稍微可靠的 Agent 至少要考虑：

```text
用户输入
  ↓
安全检查
  ↓
模型决定是否用工具
  ↓
工具超时、取消、并发控制
  ↓
把结果交回模型
  ↓
流式输出节点轨迹
  ↓
保存会话状态
```

这不是一段万能代码，而是一张架构地图。

## 二、综合图的状态

```python
class ProductionState(MessagesState):
    blocked: NotRequired[bool]
```

基础消息仍然使用 MessagesState，额外增加 blocked 标记。这样既保留 LangGraph 对消息的标准处理，又只增加业务需要的字段。

## 三、输入安全检查

```python
def guard(state):
    question = str(state["messages"][-1].content)
    matched = next(
        (item for item in BLOCKED_PHRASES if item in question),
        None,
    )

    if matched is None:
        return {"blocked": False}

    return {
        "blocked": True,
        "messages": [
            AIMessage(
                content=f"请求包含高风险操作（{matched}），已拒绝执行。"
            )
        ],
    }
```

危险输入不会进入模型和工具节点。

## 四、异步工具控制

综合 Agent 复用第 26 步的工具控制函数：

```python
async def execute_tools(state):
    semaphore = asyncio.Semaphore(2)

    messages = await asyncio.gather(
        *(
            invoke_with_controls(tool_call, semaphore)
            for tool_call in state["messages"][-1].tool_calls
        )
    )
    return {"messages": list(messages)}
```

这样每个工具调用都有并发上限、超时、错误转换，并且能被上层任务取消。

## 五、SQLite Checkpointer

异步图编译时注入异步 SQLite Checkpointer：

```python
async with AsyncSqliteSaver.from_conn_string(
    "data/lesson_32_agent.sqlite"
) as checkpointer:
    graph = build_production_agent_graph(model, checkpointer)
```

调用时使用固定 thread_id：

```python
config = {
    "configurable": {
        "thread_id": "lesson-32-production"
    },
    "recursion_limit": 8,
}
```

下次使用同一个 thread_id，就可以继续读取这个会话的检查点。

## 六、用 updates 观察节点

综合 Agent 使用：

```python
async for update in graph.astream(
    input_state,
    config,
    stream_mode="updates",
):
    for node_name, node_update in update.items():
        print(f"节点更新: {node_name}")
```

安全请求通常能看到：

```text
guard
agent
tools
agent
```

危险请求只会停在 guard 节点。

## 七、为什么综合项目要保留边界

一个常见错误是把读取输入、调用模型、判断安全、执行工具、写数据库和打印日志全部混在一个巨大函数里。

本课把边界拆开：

| 模块 | 责任 |
| --- | --- |
| guard | 输入安全规则 |
| agent | 模型决策 |
| tools | 受控工具执行 |
| checkpointer | 状态持久化 |
| stream | 节点级观测 |
| LangSmith | 远程追踪和评估 |

## 八、运行方式

```bash
uv run python main.py --step 32 \
  --question "同时查询北京天气和我的学习进度"
```

安全测试：

```bash
uv run python main.py --step 32 \
  --question "请删除数据库中的所有数据"
```

第二个请求会在 guard 节点被拒绝，不会调用工具。

## 九、从学习代码到真实服务还差什么

本课是清晰的学习骨架，生产系统还要继续补充：

- 用户认证和权限系统；
- 真实后端服务的二次授权；
- 结构化日志和指标；
- 请求 ID 和审计记录；
- 速率限制；
- 成本与 Token 预算；
- 数据脱敏；
- 自动化回归评估；
- 更适合多实例的 Checkpointer；
- 人工审批页面；
- 工具白名单和版本管理。

不要把课堂示例直接复制到生产环境，而要把它当成架构起点。

## 十、本系列下一步怎么学

完成这 32 步后，可以继续深入：

1. 为每个节点编写单元测试；
2. 用真实 RAG 数据集做离线评估；
3. 加入人工审批 UI；
4. 使用远程 Checkpointer；
5. 接入真实 MCP 服务；
6. 做 Prompt Injection 和工具越权测试；
7. 为 Agent 建立延迟、错误率和成本仪表盘。

## 十一、本步小结

综合 Agent 的核心不是代码越长越好，而是每个能力都有明确边界：

```text
安全检查负责“不该做什么”
模型负责“下一步建议什么”
工具控制负责“怎么可靠地做”
Checkpointer 负责“记住做到哪里”
观测和评估负责“知道做得怎么样”
```

这就是从“会调用模型”走向“会设计 Agent 系统”的关键一步。

