"""第 56 步：Supervisor 多 Agent 协作。"""

from typing import Any

from langgraph.graph import END, START, StateGraph
from typing_extensions import TypedDict

from schemas import SyncChatRequest


class SupervisorState(TypedDict, total=False):
    question: str
    route: str
    research: str
    draft: str
    answer: str


def build_supervisor_graph():
    def supervisor(state: SupervisorState) -> dict[str, str]:
        return {"route": "research" if state.get("question") else "finish"}

    def researcher(state: SupervisorState) -> dict[str, str]:
        return {"research": f"研究结论：{state['question']} 的关键知识点"}

    def writer(state: SupervisorState) -> dict[str, str]:
        draft = f"根据资料，{state['research']}"
        return {"draft": draft, "answer": draft}

    def finish(state: SupervisorState) -> dict[str, str]:
        return {"answer": state.get("answer", "没有可处理的问题")}

    def route(state: SupervisorState) -> str:
        return state.get("route", "finish")

    graph = StateGraph(SupervisorState)
    graph.add_node("supervisor", supervisor)
    graph.add_node("researcher", researcher)
    graph.add_node("writer", writer)
    graph.add_node("finish", finish)
    graph.add_edge(START, "supervisor")
    graph.add_conditional_edges(
        "supervisor",
        route,
        {"research": "researcher", "finish": "finish"},
    )
    graph.add_edge("researcher", "writer")
    graph.add_edge("writer", END)
    graph.add_edge("finish", END)
    return graph.compile()


def run(model: Any, request: SyncChatRequest) -> None:
    del model
    print("\n=== 第 56 步：Supervisor 多 Agent 协作 ===")
    result = build_supervisor_graph().invoke({"question": request.question})
    print(f"Supervisor 路由: {result['route']}")
    print(f"最终回答: {result['answer']}")

