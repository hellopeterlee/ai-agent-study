"""第 51 步：Inbox/Outbox 模式测试。"""

from lessons.lesson_51_inbox_outbox import InMemoryInboxOutbox, OutboxEvent


def test_task_and_outbox_are_idempotent():
    repository = InMemoryInboxOutbox()

    first = repository.submit_task("task-1", "生成周报")
    duplicate = repository.submit_task("task-1", "生成周报")

    assert first is True
    assert duplicate is False
    assert len(repository.pending_outbox()) == 1


def test_relay_and_inbox_prevent_duplicate_processing():
    repository = InMemoryInboxOutbox()
    repository.submit_task("task-1", "生成周报")
    published: list[OutboxEvent] = []

    event = repository.relay_once(published.append)
    assert event is not None
    assert event.status == "published"

    handled: list[str] = []
    assert repository.consume_once(event, "worker-1", handled.append) is True
    assert repository.consume_once(event, "worker-1", handled.append) is False
    assert handled == ["task-1"]
