---
slug: /langchain/lesson-33-agent-testing
title: "LangChain入门: 33 给 Agent 编写自动化测试"
date: 2026-12-01
authors: peterlee
tags: [LangChain, LangGraph, AI, Agent, 测试, pytest]
keywords: [LangChain入门, Agent测试, LangGraph测试, FakeListChatModel, pytest, 单元测试]
description: "从纯函数测试、假模型注入和整图测试入手，让 Agent 不再只能靠手动运行验证。"
---

前 32 步我们主要通过运行程序观察结果。

但真实项目不能每次改一个 Prompt，就手动点击和检查所有功能。

第 33 步开始学习测试：

- 测试纯函数；
- 使用假模型替代真实 API；
- 测试 LangGraph 的状态输入和输出；
- 使用 pytest 自动执行回归检查。

<!-- truncate -->

对应代码：[lesson_33_agent_testing.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_33_agent_testing.py)。

## 一、为什么 Agent 更需要测试

普通函数通常是：

```text
输入 → 输出
```

Agent 则可能是：

```text
用户输入
  ↓
Prompt
  ↓
模型
  ↓
工具
  ↓
LangGraph 节点
  ↓
最终回答
```

其中任何一步变化，都可能导致结果变化：

- Prompt 改了；
- 模型版本改了；
- 工具参数改了；
- 图增加了一个条件边；
- Checkpointer 状态字段改了；
- 安全规则改了。

如果没有自动化测试，很容易出现“新功能正常，但旧功能坏了”。

## 二、先测试纯函数

最简单的函数：

```python
def normalize_question(question: str) -> str:
    return " ".join(question.split())
```

测试：

```python
def test_normalize_question():
    assert normalize_question(
        "  LangChain   Agent  "
    ) == "LangChain Agent"
```

这种测试不需要模型、不需要网络、执行速度快，而且结果完全确定。

## 三、为什么要使用假模型

测试中不应该每次都调用真实模型，因为真实 API 速度慢、需要 Key、可能产生费用，而且返回结果不一定完全一致。

LangChain 提供了 FakeListChatModel：

```python
from langchain_core.language_models.fake_chat_models import (
    FakeListChatModel,
)

fake_model = FakeListChatModel(
    responses=["这是一个假模型回答"]
)
```

测试图：

```python
graph = build_testable_graph(fake_model)

result = graph.invoke(
    {
        "messages": [
            HumanMessage(content="你好")
        ]
    }
)

assert result["messages"][-1].content == "这是一个假模型回答"
```

这里测试的是图能否编译、节点能否接收状态、状态更新是否正确，而不是模型本身的智能程度。

## 四、测试三层结构

Agent 通常可以分成三层：

1. 工具和业务函数：测试参数校验、格式化和权限判断；
2. 节点：给节点固定状态，检查节点返回值；
3. 整图：用假模型和假工具跑完整流程。

推荐顺序：

```text
纯函数测试
  ↓
节点测试
  ↓
整图集成测试
  ↓
真实模型回归测试
```

不要一上来只做整图测试，因为整图失败时定位成本更高。

## 五、pytest 的基本结构

项目测试文件：

```text
tests/test_lesson_33_agent_testing.py
```

测试函数名以 test_ 开头：

```python
def test_graph_accepts_fake_model():
    graph = build_testable_graph(
        FakeListChatModel(responses=["测试回答"])
    )

    result = graph.invoke(
        {"messages": [HumanMessage(content="你好")]}
    )

    assert result["messages"][-1].content == "测试回答"
```

运行：

```bash
uv run pytest -q
```

## 六、测试 Agent 时应该断言什么

不要断言整段自然语言完全相等。更稳定的断言包括：

- 是否调用了指定工具；
- 是否进入安全拒绝分支；
- 是否生成了某个状态字段；
- 是否包含关键事实；
- 是否返回结构化对象；
- 是否在错误后重试；
- 是否在超过次数后停止。

例如：

```python
assert state["blocked"] is True
assert "高风险" in state["messages"][-1].content
```

## 七、如何测试失败路径

生产问题经常出现在异常分支，因此要主动测试：

- 工具超时；
- 工具不存在；
- 参数不合法；
- 模型返回空内容；
- 用户输入危险操作；
- Checkpointer 没有历史；
- MCP 服务连接失败。

测试不仅要证明正常情况能跑，还要证明异常情况会安全停止。

## 八、本步小结

```text
真实模型用于观察能力
假模型用于自动化测试
纯函数保证规则稳定
整图测试保证流程连通
异常测试保证系统安全
```

从这一课开始，你的学习项目就从“示例代码”开始接近“可维护项目”。

