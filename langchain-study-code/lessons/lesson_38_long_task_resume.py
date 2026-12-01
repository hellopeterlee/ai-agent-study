"""第 38 步：暂停和恢复长任务。"""

from typing import Any

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt
from typing_extensions import TypedDict

from schemas import SyncChatRequest


class LongTaskState(TypedDict, total=False):
    task: str
    status: str
    result: str


def build_long_task_graph(checkpointer: Any):
    """构建 prepare → wait → finish 图。wait 节点可以暂停数小时或数天。"""

    def prepare(state: LongTaskState):
        return {"status": "waiting_for_confirmation"}

    def wait_for_resume(state: LongTaskState):
        decision = interrupt(
            {
                "type": "long-task-confirmation",
                "task": state["task"],
                "message": "长任务已经准备好，是否继续执行？",
            }
        )
        if not decision.get("approved", False):
            return {"status": "cancelled", "result": "任务被用户取消"}
        return {"status": "running"}

    def finish(state: LongTaskState):
        if state["status"] == "cancelled":
            return {}
        return {
            "status": "completed",
            "result": f"任务已完成：{state['task']}",
        }

    graph = StateGraph(LongTaskState)
    graph.add_node("prepare", prepare)
    graph.add_node("wait", wait_for_resume)
    graph.add_node("finish", finish)
    graph.add_edge(START, "prepare")
    graph.add_edge("prepare", "wait")
    graph.add_edge("wait", "finish")
    graph.add_edge("finish", END)
    return graph.compile(checkpointer=checkpointer)


def run(model: Any, request: SyncChatRequest) -> None:
    """演示一次暂停和一次恢复；模型在本步中不是必需的。"""

    del model
    print("\n=== 第 38 步：长任务暂停与恢复 ===")
    graph = build_long_task_graph(InMemorySaver())
    config = {"configurable": {"thread_id": "lesson-38-long-task"}}
    paused = graph.invoke({"task": request.question}, config)
    print(f"第一次运行状态: {paused}")
    print("模拟用户稍后确认，使用 Command(resume=...) 恢复")
    resumed = graph.invoke(Command(resume={"approved": True}), config)
    print(f"恢复后的状态: {resumed}")
