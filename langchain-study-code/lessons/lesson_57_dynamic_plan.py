"""第 57 步：动态任务规划和并行分发。"""

import operator
from typing import Annotated, Any

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send
from typing_extensions import TypedDict

from schemas import SyncChatRequest


class PlanState(TypedDict, total=False):
    question: str
    steps: list[str]
    results: Annotated[list[str], operator.add]
    answer: str


def build_plan_graph():
    def planner(state: PlanState) -> dict[str, list[str]]:
        question = state["question"]
        return {"steps": [f"检索：{question}", "整理重点", "检查遗漏"]}

    def dispatch(state: PlanState) -> list[Send]:
        return [Send("worker", {"steps": [step]}) for step in state["steps"]]

    def worker(state: PlanState) -> dict[str, list[str]]:
        return {"results": [f"完成 {state['steps'][0]}"]}

    def summarize(state: PlanState) -> dict[str, str]:
        return {"answer": "；".join(state.get("results", []))}

    graph = StateGraph(PlanState)
    graph.add_node("planner", planner)
    graph.add_node("worker", worker)
    graph.add_node("summarize", summarize)
    graph.add_edge(START, "planner")
    graph.add_conditional_edges("planner", dispatch, ["worker"])
    graph.add_edge("worker", "summarize")
    graph.add_edge("summarize", END)
    return graph.compile()


def run(model: Any, request: SyncChatRequest) -> None:
    del model
    print("\n=== 第 57 步：动态任务规划与并行分发 ===")
    result = build_plan_graph().invoke({"question": request.question})
    print(f"拆分任务数: {len(result['steps'])}")
    print(f"汇总结果: {result['answer']}")

