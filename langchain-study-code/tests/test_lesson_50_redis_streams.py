"""第 50 步：Redis Streams 事件总线测试。"""

from lessons.lesson_50_redis_streams import InMemoryEventBus, StreamEvent


def test_event_bus_publishes_consumes_and_acknowledges():
    bus = InMemoryEventBus()
    event_id = bus.publish(
        "task.created",
        "task-1",
        {"question": "生成周报"},
    )
    received: list[StreamEvent] = []

    consumed = bus.consume_once(received.append)

    assert event_id == "1-0"
    assert consumed is not None
    assert received[0].event_type == "task.created"
    assert received[0].task_id == "task-1"
    assert received[0].payload == {"question": "生成周报"}
    assert bus.acknowledged == ["1-0"]


def test_empty_event_bus_returns_none():
    bus = InMemoryEventBus()

    assert bus.consume_once(lambda event: None) is None
