"""第 67 步：使用 interrupt 实现可恢复的人审流程。"""

from typing import Any
from uuid import uuid4

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt
from typing_extensions import TypedDict

from schemas import SyncChatRequest
from settings import get_settings


class ApprovalState(TypedDict, total=False):
    action: str
    approved: bool
    status: str
    result: str


def build_approval_graph(checkpointer: Any):
    def request_approval(state: ApprovalState) -> dict[str, bool]:
        decision = interrupt(
            {
                "type": "human-approval",
                "action": state["action"],
                "message": "请确认是否执行这个有副作用的动作",
            }
        )
        return {"approved": bool(decision.get("approved", False))}

    def route(state: ApprovalState) -> str:
        return "execute" if state.get("approved") else "reject"

    def execute(state: ApprovalState) -> dict[str, str]:
        return {"status": "completed", "result": f"已执行：{state['action']}"}

    def reject(state: ApprovalState) -> dict[str, str]:
        return {"status": "cancelled", "result": f"已拒绝：{state['action']}"}

    graph = StateGraph(ApprovalState)
    graph.add_node("request_approval", request_approval)
    graph.add_node("execute", execute)
    graph.add_node("reject", reject)
    graph.add_edge(START, "request_approval")
    graph.add_conditional_edges("request_approval", route)
    graph.add_edge("execute", END)
    graph.add_edge("reject", END)
    return graph.compile(checkpointer=checkpointer)


def pause_and_resume(checkpointer: Any, action: str) -> tuple[Any, Any]:
    graph = build_approval_graph(checkpointer)
    config = {"configurable": {"thread_id": f"lesson-67-{uuid4().hex}"}}
    paused = graph.invoke({"action": action}, config)
    resumed = graph.invoke(Command(resume={"approved": True}), config)
    return paused, resumed


def _run_postgres(action: str) -> tuple[Any, Any]:
    with PostgresSaver.from_conn_string(get_settings().postgres_dsn) as checkpointer:
        checkpointer.setup()
        graph = build_approval_graph(checkpointer)
        config = {"configurable": {"thread_id": f"lesson-67-{uuid4().hex}"}}
        paused = graph.invoke({"action": action}, config)
        resumed = graph.invoke(Command(resume={"approved": True}), config)
    return paused, resumed


def run(model: Any, request: SyncChatRequest) -> None:
    del model
    print("\n=== 第 67 步：Human-in-the-loop 审批 ===")
    try:
        paused, resumed = _run_postgres(request.question)
        backend = "ServBay PostgreSQL Checkpointer"
    except Exception as exc:  # noqa: BLE001 - 教学环境保留离线降级路径
        print(f"PostgreSQL Checkpointer 不可用，原因类型: {type(exc).__name__}")
        paused, resumed = pause_and_resume(InMemorySaver(), request.question)
        backend = "InMemorySaver（降级演示）"
    print(f"持久化后端: {backend}")
    print(f"暂停结果包含中断: {'__interrupt__' in paused}")
    print(f"恢复状态: {resumed.get('status')} | {resumed.get('result')}")
