"""第 33 步：为 LangGraph Agent 编写可重复的测试。"""

from typing import Any

from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langchain_core.messages import HumanMessage
from langgraph.graph import END, START, MessagesState, StateGraph

from schemas import SyncChatRequest


def normalize_question(question: str) -> str:
    """一个容易测试的纯函数：清理用户问题的首尾空白。"""

    return " ".join(question.split())


def build_testable_graph(model: Any):
    """创建一个可以注入假模型的最小 LangGraph。"""

    def call_model(state: MessagesState):
        response = model.invoke(state["messages"])
        return {"messages": [response]}

    graph = StateGraph(MessagesState)
    graph.add_node("chat", call_model)
    graph.add_edge(START, "chat")
    graph.add_edge("chat", END)
    return graph.compile()


def run_test_suite() -> None:
    """运行不需要真实 API 的测试，演示单元测试和图测试的区别。"""

    assert normalize_question("  LangChain   Agent  ") == "LangChain Agent"

    fake_model = FakeListChatModel(responses=["这是一个假模型回答"])
    graph = build_testable_graph(fake_model)
    result = graph.invoke({"messages": [HumanMessage(content="你好")]})
    assert result["messages"][-1].content == "这是一个假模型回答"


def run(model: Any, request: SyncChatRequest) -> None:
    """运行本地测试，并展示真实问题应该如何被测试图接收。"""

    del model, request
    print("\n=== 第 33 步：Agent 测试 ===")
    run_test_suite()
    print("纯函数测试: 通过")
    print("LangGraph 假模型集成测试: 通过")
    print("测试原则：固定输入、注入假模型、断言状态和输出")
