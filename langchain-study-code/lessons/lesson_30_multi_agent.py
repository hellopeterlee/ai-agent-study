"""第 30 步：使用 LangGraph 编排 Planner、Researcher 和 Writer。"""

from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from typing_extensions import TypedDict

from schemas import SyncChatRequest


class CollaborationState(TypedDict, total=False):
    """三个角色共享的工作状态。"""

    question: str
    plan: str
    research: str
    answer: str


def build_multi_agent_graph(model: Any):
    """创建 planner → researcher → writer 的多 Agent 流程。"""

    def planner(state: CollaborationState):
        response = model.invoke(
            [
                SystemMessage(
                    content=(
                        "你是 Planner。把用户问题拆成 2 到 4 个清晰的研究要点，"
                        "只输出计划，不要直接写最终答案。"
                    )
                ),
                HumanMessage(content=state["question"]),
            ]
        )
        return {"plan": str(response.content)}

    def researcher(state: CollaborationState):
        response = model.invoke(
            [
                SystemMessage(
                    content=(
                        "你是 Researcher。根据用户问题和研究计划，整理准确、"
                        "适合初学者理解的事实。把不确定的内容标记出来。"
                    )
                ),
                HumanMessage(
                    content=(
                        f"用户问题：{state['question']}\n"
                        f"研究计划：{state['plan']}"
                    )
                ),
            ]
        )
        return {"research": str(response.content)}

    def writer(state: CollaborationState):
        response = model.invoke(
            [
                SystemMessage(
                    content=(
                        "你是 Writer。根据研究结果回答用户，不要提到内部角色。"
                        "先给结论，再用分点解释，避免编造研究结果中没有的事实。"
                    )
                ),
                HumanMessage(
                    content=(
                        f"用户问题：{state['question']}\n"
                        f"研究结果：{state['research']}"
                    )
                ),
            ]
        )
        return {"answer": str(response.content)}

    graph = StateGraph(CollaborationState)
    graph.add_node("planner", planner)
    graph.add_node("researcher", researcher)
    graph.add_node("writer", writer)
    graph.add_edge(START, "planner")
    graph.add_edge("planner", "researcher")
    graph.add_edge("researcher", "writer")
    graph.add_edge("writer", END)
    return graph.compile()


def run(model: Any, request: SyncChatRequest) -> None:
    """运行三个角色，并打印每个角色的中间产物。"""

    print("\n=== 第 30 步：多 Agent 协作 ===")
    graph = build_multi_agent_graph(model)
    state = graph.invoke({"question": request.question})
    print(f"Planner 计划:\n{state['plan']}\n")
    print(f"Researcher 资料:\n{state['research']}\n")
    print(f"Writer 最终回答:\n{state['answer']}")
