"""第 41-44 步配套测试。"""

from fastapi.testclient import TestClient

from knowledge import retrieve_documents
from lessons.lesson_41_task_persistence import InMemoryTaskStore, TaskService
from lessons.lesson_42_multitenant_auth import app as tenant_app
from lessons.lesson_43_rag_quality import citation_coverage, retrieval_metrics
from lessons.lesson_44_tool_idempotency import OrderService


def test_task_service_moves_task_to_completed():
    service = TaskService(InMemoryTaskStore())
    record = service.submit("生成报告")
    result = service.process_once(lambda question: f"完成：{question}")
    assert result is not None
    assert result.task_id == record.task_id
    assert result.status == "completed"


def test_tenant_api_rejects_missing_key():
    response = TestClient(tenant_app).post(
        "/lessons/42/chat",
        json={"conversation_id": "c1", "question": "你好"},
    )
    assert response.status_code == 401


def test_rag_metrics_and_citation_coverage():
    metrics = retrieval_metrics(retrieve_documents)
    assert metrics["recall"] > 0
    assert citation_coverage(["langgraph.md"], {"langgraph.md"}) == 1.0


def test_order_creation_is_idempotent_and_rolls_back():
    service = OrderService()
    first = service.create_order("key", "user", "item")
    second = service.create_order("key", "user", "item")
    assert first == second
    try:
        service.create_order("failed", "user", "item", fail_after_write=True)
    except RuntimeError:
        pass
    assert len(service.orders) == 1
