"""第 49 步：使用 PostgreSQL Checkpointer 实现 Durable Execution。"""

from typing import Any
from uuid import uuid4

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt
from typing_extensions import TypedDict

from schemas import SyncChatRequest
from settings import get_settings


class DurableWorkflowState(TypedDict, total=False):
    task: str
    status: str
    result: str


def build_durable_graph(checkpointer: Any):
    """构建一个可暂停的图；状态由 checkpointer 按 thread_id 保存。"""

    def prepare(state: DurableWorkflowState) -> dict[str, str]:
        del state
        return {"status": "waiting_for_approval"}

    def wait_for_approval(state: DurableWorkflowState) -> dict[str, str]:
        decision = interrupt(
            {
                "type": "durable-execution-approval",
                "task": state["task"],
                "message": "任务已经准备好，是否继续执行？",
            }
        )
        if not decision.get("approved", False):
            return {"status": "cancelled"}
        return {"status": "running"}

    def finish(state: DurableWorkflowState) -> dict[str, str]:
        if state["status"] == "cancelled":
            return {"result": "任务被用户取消"}
        return {
            "status": "completed",
            "result": f"任务已完成：{state['task']}",
        }

    graph = StateGraph(DurableWorkflowState)
    graph.add_node("prepare", prepare)
    graph.add_node("wait_for_approval", wait_for_approval)
    graph.add_node("finish", finish)
    graph.add_edge(START, "prepare")
    graph.add_edge("prepare", "wait_for_approval")
    graph.add_edge("wait_for_approval", "finish")
    graph.add_edge("finish", END)
    return graph.compile(checkpointer=checkpointer)


def pause_and_resume(
    checkpointer: Any,
    task: str,
    thread_id: str,
    decision: dict[str, bool],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """暂停后重新构建 Graph，再用同一个 thread_id 恢复。"""

    config = {"configurable": {"thread_id": thread_id}}
    paused = build_durable_graph(checkpointer).invoke({"task": task}, config)
    resumed = build_durable_graph(checkpointer).invoke(
        Command(resume=decision),
        config,
    )
    return paused, resumed


def _run_with_postgres(task: str, thread_id: str) -> tuple[dict[str, Any], dict[str, Any]]:
    """分别创建两个 PostgreSQL Checkpointer，模拟进程重启。"""

    settings = get_settings()
    config = {"configurable": {"thread_id": thread_id}}
    with PostgresSaver.from_conn_string(settings.postgres_dsn) as checkpointer:
        checkpointer.setup()
        paused = build_durable_graph(checkpointer).invoke({"task": task}, config)

    with PostgresSaver.from_conn_string(settings.postgres_dsn) as checkpointer:
        resumed = build_durable_graph(checkpointer).invoke(
            Command(resume={"approved": True}),
            config,
        )
    return paused, resumed


def run(model: Any, request: SyncChatRequest) -> None:
    """优先使用 ServBay PostgreSQL，失败时用内存实现继续演示。"""

    del model
    print("\n=== 第 49 步：LangGraph Durable Execution ===")
    thread_id = f"lesson-49-{uuid4().hex}"
    try:
        paused, resumed = _run_with_postgres(request.question, thread_id)
        backend = "ServBay PostgreSQL Checkpointer"
    except Exception as exc:  # noqa: BLE001 - 课程演示需要保留离线降级路径
        print(f"PostgreSQL Checkpointer 不可用，原因类型: {type(exc).__name__}")
        paused, resumed = pause_and_resume(
            InMemorySaver(),
            request.question,
            thread_id,
            {"approved": True},
        )
        backend = "InMemorySaver（降级演示）"
    print(f"持久化后端: {backend}")
    print(f"暂停状态: {paused}")
    print(f"恢复状态: {resumed}")
