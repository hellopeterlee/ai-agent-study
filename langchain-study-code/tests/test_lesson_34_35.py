"""第 34、35 步配套测试。"""

from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from lessons.lesson_34_offline_evaluation import (
    EvaluationCase,
    evaluate_chain,
    keyword_score,
)
from lessons.lesson_35_fastapi_stream import app, get_model


def test_offline_evaluation_is_deterministic():
    assert keyword_score("Runnable 可以组成链", ("Runnable", "链")) == 1.0
    report = evaluate_chain(
        lambda question: "Runnable 链 节点 边 工具",
        (EvaluationCase("x", ("Runnable", "链")),),
    )
    assert report["average"] == 1.0


def test_fastapi_stream_endpoint_returns_sse():
    app.dependency_overrides[get_model] = lambda: FakeListChatModel(
        responses=["流式回答"]
    )
    try:
        response = TestClient(app).get(
            "/lessons/35/stream",
            params={"question": "你好"},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert all(character in response.text for character in "流式回答")
    assert "[DONE]" in response.text
