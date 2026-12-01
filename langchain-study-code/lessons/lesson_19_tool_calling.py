"""第 19 步：让模型调用 Python 工具。"""

from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import BaseTool, tool

from schemas import SyncChatRequest


@tool
def get_weather(city: str) -> str:
    """查询城市天气。这里使用固定数据模拟天气 API。"""

    weather_data = {
        "北京": "晴，12 到 24 摄氏度，空气质量良好。",
        "上海": "多云，16 到 22 摄氏度，可能有短时阵雨。",
        "广州": "小雨，20 到 27 摄氏度，出门建议带伞。",
    }
    return weather_data.get(city, f"暂时没有 {city} 的天气数据。")


@tool
def lookup_learning_progress(topic: str) -> str:
    """查询 LangChain 学习主题的课程进度。"""

    progress_data = {
        "LangChain": "已学习：模型调用、LCEL、RAG、LangGraph 和 Tool Calling。",
        "Runnable": "已学习：Runnable、LCEL、RunnableParallel 和 RunnableLambda。",
        "RAG": "已学习：关键词检索、向量检索、文档切分、MMR、混合检索和 LLM Reranker。",
        "Agent": "当前正在学习：Tool Calling；下一步可以学习 LangGraph Agent。",
    }
    return progress_data.get(topic, f"暂时没有 {topic} 的学习记录。")


TOOLS: list[BaseTool] = [get_weather, lookup_learning_progress]
TOOL_MAP = {item.name: item for item in TOOLS}


def execute_tool_calls(message: AIMessage) -> list[ToolMessage]:
    """执行模型提出的工具调用，并把结果包装成 ToolMessage。"""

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


def run(model: Any, request: SyncChatRequest) -> None:
    """演示模型决定调用工具、程序执行工具、模型生成最终回答。"""

    print("\n=== 第 19 步：Tool Calling 工具调用 ===")
    print("核心概念：模型决策 → Python 执行工具 → 模型组织最终回答")

    model_with_tools = model.bind_tools(TOOLS)
    messages = [
        SystemMessage(
            content=(
                "你是一位 LangChain 老师。需要查询天气或学习进度时，"
                "请优先调用合适的工具；拿到工具结果后再用中文回答。"
            )
        ),
        HumanMessage(content=request.question),
    ]

    first_response = model_with_tools.invoke(messages)
    if not isinstance(first_response, AIMessage):
        print(f"模型返回了非 AIMessage：{first_response}")
        return

    print(f"模型第一次回答: {first_response.content}")
    print(f"模型提出的工具调用: {first_response.tool_calls}")
    if not first_response.tool_calls:
        print("本次问题不需要调用工具；可以尝试：查询北京的天气")
        return

    tool_messages = execute_tool_calls(first_response)
    for tool_message in tool_messages:
        print(f"工具执行结果: {tool_message.content}")

    final_response = model_with_tools.invoke(
        [*messages, first_response, *tool_messages]
    )
    print(f"\n模型最终回答: {final_response.content}")
