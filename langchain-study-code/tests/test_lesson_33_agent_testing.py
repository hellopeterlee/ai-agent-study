"""第 33 步配套测试。"""

from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langchain_core.messages import HumanMessage

from lessons.lesson_33_agent_testing import build_testable_graph, normalize_question


def test_normalize_question():
    assert normalize_question("  LangChain   Agent  ") == "LangChain Agent"


def test_graph_accepts_fake_model():
    graph = build_testable_graph(FakeListChatModel(responses=["测试回答"]))
    result = graph.invoke({"messages": [HumanMessage(content="你好")]})
    assert result["messages"][-1].content == "测试回答"
