"""第 65 步：使用 LangGraph Subgraph 拆分可复用的 Agent 子流程。"""

from typing import Any

from langgraph.graph import END, START, StateGraph
from typing_extensions import TypedDict

from schemas import SyncChatRequest


class ResearchState(TypedDict, total=False):
    question: str
    facts: list[str]


class EnterpriseState(TypedDict, total=False):
    question: str
    facts: list[str]
    answer: str


def build_research_subgraph():
    """子图拥有自己的状态，只负责检索和整理事实。"""

    def collect_facts(state: ResearchState) -> dict[str, list[str]]:
        question = state.get("question", "")
        return {
            "facts": [
                f"研究问题是：{question}",
                "Subgraph 可以把一组节点封装成可复用的子流程。",
            ]
        }

    graph = StateGraph(ResearchState)
    graph.add_node("collect_facts", collect_facts)
    graph.add_edge(START, "collect_facts")
    graph.add_edge("collect_facts", END)
    return graph.compile()


def build_enterprise_graph():
    research_subgraph = build_research_subgraph()

    def research(state: EnterpriseState) -> dict[str, list[str]]:
        result = research_subgraph.invoke({"question": state["question"]})
        return {"facts": result["facts"]}

    def write_answer(state: EnterpriseState) -> dict[str, str]:
        return {"answer": "；".join(state.get("facts", []))}

    graph = StateGraph(EnterpriseState)
    graph.add_node("research", research)
    graph.add_node("write_answer", write_answer)
    graph.add_edge(START, "research")
    graph.add_edge("research", "write_answer")
    graph.add_edge("write_answer", END)
    return graph.compile()


def run(model: Any, request: SyncChatRequest) -> None:
    del model
    result = build_enterprise_graph().invoke({"question": request.question})
    print("\n=== 第 65 步：LangGraph Subgraph ===")
    print(f"子图事实数量: {len(result['facts'])}")
    print(f"父图答案: {result['answer']}")
