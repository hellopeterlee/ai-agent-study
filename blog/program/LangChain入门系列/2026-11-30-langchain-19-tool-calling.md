---
slug: /langchain/lesson-19-tool-calling
title: "LangChain入门: 19 Tool Calling 工具调用"
date: 2026-11-30
authors: peterlee
tags: [LangChain, AI, Agent]
keywords: [LangChain入门, Tool Calling, bind_tools, Agent, 工具调用]
description: "从零理解 LangChain Tool Calling：让模型决定何时调用 Python 工具，并完成工具结果回传和最终回答。"
---

到第 18 步，我们已经学会了 RAG、混合检索和 LLM Reranker。模型现在可以先查资料，再根据资料回答问题。

<!-- truncate -->

对应代码：[lesson_19_tool_calling.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_19_tool_calling.py)。

但是，模型仍然只是“生成文字”。它不能真的查询天气、读取数据库、调用接口，也不能直接执行我们本地的 Python 函数。

第 19 步学习 Tool Calling，也就是工具调用。完成这一课后，你会看到下面这条完整链路：

```text
用户提问
  ↓
模型判断是否需要工具
  ↓
模型提出工具名和参数
  ↓
Python 程序真正执行工具
  ↓
程序把工具结果交回模型
  ↓
模型生成最终回答
```

这就是很多 Agent 应用的基础。

## 一、Tool Calling 到底是什么

先看一个生活中的例子。

你问普通聊天模型：

```text
北京现在的天气怎么样？
```

模型可能会根据训练数据“猜”一个答案。但它并没有真正访问天气服务，所以答案可能已经过时，甚至完全不准确。

如果我们给模型一个工具：

```python
get_weather(city="北京")
```

模型就可以告诉程序：

```json
{
  "name": "get_weather",
  "args": {
    "city": "北京"
  }
}
```

注意，模型通常不会直接执行 Python 函数。它只是返回一个“工具调用请求”。真正执行函数的是我们的 Python 程序。

所以，Tool Calling 不是“模型获得了电脑权限”，而是：

> 我们把允许模型使用的函数描述给它，模型选择函数和参数，程序再按照白名单执行函数。

这一点非常重要，也和安全有关。

## 二、Tool、Function 和 API 是什么关系

在本课中，我们会用一个 Python 函数作为工具：

```python
from langchain_core.tools import tool


@tool
def get_weather(city: str) -> str:
    """查询城市天气。"""

    return f"{city}今天晴天"
```

这里有三个层次：

1. get_weather 是普通的 Python 函数。
2. 加上 @tool 后，它会变成 LangChain 的 StructuredTool。
3. 绑定到模型后，模型就能看到这个工具的名字、描述和参数结构。

如果工具内部调用天气 API，那么关系是：

```text
模型
  ↓ 提出 get_weather(city="北京")
Python 工具函数
  ↓ 发起 HTTP 请求
天气服务 API
  ↓ 返回天气数据
Python 工具函数
  ↓ 返回给模型
模型
```

本项目为了方便学习，没有真正调用天气服务，而是用固定字典模拟 API。理解调用流程以后，把字典替换成真实 HTTP 请求即可。

## 三、第一步：把 Python 函数声明成工具

本项目中的天气工具如下：

```python
from langchain_core.tools import tool


@tool
def get_weather(city: str) -> str:
    """查询城市天气。这里使用固定数据模拟天气 API。"""

    weather_data = {
        "北京": "晴，12 到 24 摄氏度，空气质量良好。",
        "上海": "多云，16 到 22 摄氏度，可能有短时阵雨。",
        "广州": "小雨，20 到 27 摄氏度，出门建议带伞。",
    }
    return weather_data.get(city, f"暂时没有 {city} 的天气数据。")
```

### 1. @tool 做了什么

@tool 是一个装饰器。它把普通函数包装成 LangChain 能识别的工具对象。

包装之后，这个对象不仅能执行，还拥有工具描述和参数模式：

```python
print(get_weather.name)
print(get_weather.description)
print(get_weather.args_schema)
```

大致可以理解为：

```text
工具名：get_weather
工具描述：查询城市天气。这里使用固定数据模拟天气 API。
参数：city，类型是字符串
```

模型正是通过这些信息，判断什么时候应该使用这个工具。

### 2. 为什么参数要写类型注解

下面的写法比较清楚：

```python
def get_weather(city: str) -> str:
    ...
```

模型可以知道：

- 参数名是 city
- 参数类型是字符串
- 函数返回一段字符串

如果写成下面这样，信息就少了很多：

```python
def get_weather(value):
    ...
```

value 没有业务意义，模型也不容易理解它到底应该填写城市、日期还是用户编号。

因此，工具参数应该遵循一个原则：

> 参数名要有业务意义，类型要明确，函数说明要说清楚用途。

## 四、工具的描述为什么重要

工具描述不是给人看的注释那么简单，它会参与生成工具的说明，模型会根据它做选择。

例如：

```python
@tool
def lookup_learning_progress(topic: str) -> str:
    """查询 LangChain 学习主题的课程进度。"""

    ...
```

模型看到的不是函数内部的全部实现，而是类似下面的工具说明：

```text
工具名：lookup_learning_progress
用途：查询 LangChain 学习主题的课程进度
参数：topic，学习主题
```

当用户问“RAG 学到哪一步了”时，模型就可能选择这个工具。

如果描述写得很模糊：

```python
@tool
def lookup(value: str) -> str:
    """查询。"""
```

模型很难知道这个工具应该处理什么问题。

工具描述的好坏会影响：

- 模型是否选择这个工具
- 模型是否选择了正确的工具
- 模型传入的参数是否正确
- 多个工具都存在时，模型如何区分它们

## 五、第二步：把工具绑定给模型

工具声明完成后，需要使用 bind_tools 绑定到模型：

```python
tools = [get_weather, lookup_learning_progress]
model_with_tools = model.bind_tools(tools)
```

这里的 model_with_tools 不是一个全新的模型，而是一个“带有工具说明的模型调用对象”。

之后调用它：

```python
response = model_with_tools.invoke("请查询北京的天气")
```

模型就有机会返回工具调用，而不只是普通文本。

可以把 bind_tools 理解成：

```text
原始模型
  + 工具名称
  + 工具描述
  + 参数结构
  = 能够提出工具调用的模型对象
```

注意：bind_tools 只是把工具说明交给模型，并不代表 Python 函数已经执行。

## 六、第三步：查看模型提出的工具调用

调用模型后，返回值通常是一个 AIMessage：

```python
from langchain_core.messages import AIMessage


response = model_with_tools.invoke(messages)

if isinstance(response, AIMessage):
    print(response.content)
    print(response.tool_calls)
```

如果模型决定查询天气， response.tool_calls 可能类似这样：

```python
[
    {
        "name": "get_weather",
        "args": {"city": "北京"},
        "id": "call_123",
        "type": "tool_call",
    }
]
```

重点看三个字段。

### name

工具名称。程序需要根据这个名称，从允许执行的工具表里找到工具。

### args

工具参数。这里的 city 就是模型根据函数参数定义生成的。

### id

这一次工具调用的唯一标识。执行工具后， ToolMessage 必须使用同一个 tool_call_id，这样模型才能知道这个结果对应哪个调用。

## 七、第四步：Python 真正执行工具

为了安全，我们一般会建立一个工具白名单：

```python
TOOLS = [get_weather, lookup_learning_progress]
TOOL_MAP = {item.name: item for item in TOOLS}
```

然后根据模型返回的工具名查找工具：

```python
for tool_call in response.tool_calls:
    tool_name = tool_call["name"]
    selected_tool = TOOL_MAP.get(tool_name)

    if selected_tool is None:
        result = f"工具 {tool_name} 不存在。"
    else:
        result = selected_tool.invoke(tool_call["args"])

    print(result)
```

这里有一个非常重要的安全原则：

```python
# 不推荐：根据模型返回的字符串动态执行任意代码
eval(model_output)

# 推荐：只从我们明确允许的工具表中查找
selected_tool = TOOL_MAP.get(tool_name)
```

模型可以提出调用请求，但最终能不能执行，应该由程序控制。

## 八、第五步：把工具结果包装成 ToolMessage

工具执行完以后，不能只把结果打印到终端，还要把结果交回模型：

```python
from langchain_core.messages import ToolMessage


tool_message = ToolMessage(
    content=str(result),
    tool_call_id=tool_call["id"],
    name=tool_name,
)
```

ToolMessage 是专门表示“工具执行结果”的消息类型。

完整的消息顺序应该是：

```text
HumanMessage：用户的问题
AIMessage：模型提出工具调用
ToolMessage：程序执行工具后的结果
AIMessage：模型根据工具结果生成最终回答
```

消息顺序不能随意丢失。尤其是 ToolMessage，必须对应前面 AIMessage 中的 tool_call_id。

## 九、完整的工具调用闭环

下面是本课的核心代码：

```python
from typing import Any

from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_core.tools import BaseTool, tool


@tool
def get_weather(city: str) -> str:
    """查询城市天气。这里使用固定数据模拟天气 API。"""

    weather_data = {
        "北京": "晴，12 到 24 摄氏度，空气质量良好。",
        "上海": "多云，16 到 22 摄氏度，可能有短时阵雨。",
        "广州": "小雨，20 到 27 摄氏度，出门建议带伞。",
    }
    return weather_data.get(city, f"暂时没有 {city} 的天气数据。")


TOOLS: list[BaseTool] = [get_weather]
TOOL_MAP = {item.name: item for item in TOOLS}


def execute_tool_calls(message: AIMessage) -> list[ToolMessage]:
    """执行模型提出的工具调用。"""

    tool_messages: list[ToolMessage] = []
    for tool_call in message.tool_calls:
        tool_name = tool_call["name"]
        selected_tool = TOOL_MAP.get(tool_name)
        if selected_tool is None:
            result = f"工具 {tool_name} 不存在。"
        else:
            result = selected_tool.invoke(tool_call["args"])

        tool_messages.append(
            ToolMessage(
                content=str(result),
                tool_call_id=str(tool_call["id"]),
                name=tool_name,
            )
        )
    return tool_messages


def ask_with_tools(model: Any, question: str) -> None:
    model_with_tools = model.bind_tools(TOOLS)
    messages = [
        SystemMessage(
            content="需要查询天气时，请调用工具；拿到结果后再用中文回答。"
        ),
        HumanMessage(content=question),
    ]

    # 第一次调用：模型决定是否需要工具
    first_response = model_with_tools.invoke(messages)
    if not isinstance(first_response, AIMessage):
        return

    if not first_response.tool_calls:
        print(first_response.content)
        return

    # Python 执行工具
    tool_messages = execute_tool_calls(first_response)

    # 第二次调用：模型阅读工具结果并生成最终回答
    final_response = model_with_tools.invoke(
        [*messages, first_response, *tool_messages]
    )
    print(final_response.content)
```

这段代码可以拆成两个模型调用：

```text
第一次 invoke：要不要调用工具？调用哪个？参数是什么？
第二次 invoke：工具返回了什么？如何把结果组织成自然语言？
```

模型本身不会自动帮你执行 Python 函数。中间的工具执行步骤，是我们编写的程序完成的。

## 十、本项目中的两个工具

本课源码是：

```text
lessons/lesson_19_tool_calling.py
```

里面定义了两个工具：

```python
@tool
def get_weather(city: str) -> str:
    ...


@tool
def lookup_learning_progress(topic: str) -> str:
    ...
```

当用户输入：

```text
请查询北京的天气，并告诉我是否适合学习 LangChain
```

模型可能一次提出两个工具调用：

```python
[
    {
        "name": "get_weather",
        "args": {"city": "北京"},
    },
    {
        "name": "lookup_learning_progress",
        "args": {"topic": "LangChain"},
    },
]
```

程序会按顺序执行两个工具，然后把两个结果一起交回模型。

这说明 Tool Calling 不一定只能调用一个工具。模型可以根据问题拆分任务，同时请求多个工具。

## 十一、如何运行第 19 步

在项目根目录执行：

```bash
uv run python main.py --step 19 --question "请查询北京的天气"
```

或者使用本项目虚拟环境：

```bash
.venv/bin/python main.py --step 19 --question "请查询北京的天气"
```

如果问题没有涉及工具，例如：

```bash
uv run python main.py --step 19 --question "什么是 LangChain？"
```

模型可能直接回答，不产生 tool_calls。这不是错误，而是模型判断当前问题不需要工具。

## 十二、常见问题

### 1. 为什么模型没有调用工具

常见原因有：

- 用户问题不需要这个工具
- 工具描述写得不清楚
- 当前模型或模型服务不支持 Tool Calling
- 系统提示词没有说明什么时候使用工具
- 工具参数和用户问题无法匹配

可以先打印：

```python
print(response.content)
print(response.tool_calls)
```

如果 tool_calls 是空列表，说明模型这次没有提出工具调用。

### 2. bind_tools 是不是执行工具

不是。

```python
model_with_tools = model.bind_tools(TOOLS)
```

这一步只是把工具的说明绑定给模型。真正执行工具的是：

```python
selected_tool.invoke(tool_call["args"])
```

### 3. 为什么必须保留 tool_call_id

因为一次回答中可能有多个工具调用。模型需要通过 ID 区分：

```text
call_001 对应天气结果
call_002 对应学习进度结果
```

如果 ToolMessage 的 ID 不匹配，模型服务可能报错，或者无法正确理解工具结果。

### 4. 可以让模型执行任意 Python 代码吗

不建议，也不应该直接这样做。

模型输出是不可信输入。生产系统应该：

- 只允许调用明确注册的工具
- 校验工具参数
- 限制工具访问范围
- 对数据库操作区分读写权限
- 对发送消息、删除数据等操作增加人工确认
- 记录每一次工具调用和返回结果

## 十三、Tool Calling 和 Agent 的关系

Tool Calling 是 Agent 的基础能力，但 Tool Calling 本身还不是完整 Agent。

本课的流程是固定的：

```text
调用模型一次
→ 执行工具
→ 调用模型一次
→ 结束
```

真正的 Agent 往往可以循环：

```text
调用模型
  ↓
需要工具？——否——→ 输出答案
  ↓ 是
执行工具
  ↓
把结果交回模型
  ↓
继续判断是否需要下一个工具
```

例如用户问：

```text
查一下北京天气，如果下雨，就帮我推荐室内学习计划；如果不下雨，告诉我适合去哪里学习。
```

模型可能需要：

1. 调用天气工具
2. 读取天气结果
3. 根据结果选择另一个工具或直接回答

这种“根据中间结果继续决定下一步”的循环，就是 Agent 编排要解决的问题。下一步可以用 LangGraph 把这个循环画成节点和边。

## 十四、本课小练习

### 练习 1：增加一个计算工具

增加一个安全的加法工具：

```python
@tool
def add_numbers(left: int, right: int) -> str:
    """计算两个整数的和。"""

    return str(left + right)
```

然后把它放进 TOOLS：

```python
TOOLS = [get_weather, lookup_learning_progress, add_numbers]
```

运行：

```bash
uv run python main.py --step 19 --question "请计算 12 加 30"
```

### 练习 2：增加一个时间工具

使用 Python 的 datetime 定义一个工具，观察模型什么时候会调用它。

### 练习 3：故意修改工具描述

把天气工具的描述改得非常模糊，再观察模型是否还会准确选择它。这个练习可以帮助你理解工具描述对模型决策的影响。

## 十五、总结

这一课最重要的不是记住某一行 API，而是理解职责分工：

```text
模型：理解用户意图，决定调用哪个工具，生成参数
程序：检查工具是否允许，执行真实函数，返回工具结果
模型：根据工具结果生成用户能看懂的回答
```

核心 API 有三个：

```python
@tool
model.bind_tools(tools)
ToolMessage(...)
```

到这里，你已经从“模型只会生成文字”迈进到“模型可以使用外部能力”。下一步将把这个工具调用闭环交给 LangGraph 编排，学习一个真正可以循环调用工具的 Agent。

