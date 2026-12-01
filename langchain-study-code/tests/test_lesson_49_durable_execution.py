"""第 49 步：PostgreSQL Checkpointer 课程测试。"""

from langgraph.checkpoint.memory import InMemorySaver

from lessons.lesson_49_durable_execution import pause_and_resume


def test_workflow_can_resume_after_graph_rebuild():
    paused, resumed = pause_and_resume(
        InMemorySaver(),
        task="生成周报",
        thread_id="test-lesson-49-approve",
        decision={"approved": True},
    )

    assert paused["status"] == "waiting_for_approval"
    assert "__interrupt__" in paused
    assert resumed["status"] == "completed"
    assert resumed["result"] == "任务已完成：生成周报"


def test_workflow_can_resume_with_rejection():
    _, resumed = pause_and_resume(
        InMemorySaver(),
        task="发送通知",
        thread_id="test-lesson-49-reject",
        decision={"approved": False},
    )

    assert resumed["status"] == "cancelled"
    assert resumed["result"] == "任务被用户取消"
