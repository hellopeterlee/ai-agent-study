"""第 27 步：使用 SQLite Checkpointer 持久化 LangGraph 状态。"""

from pathlib import Path
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, MessagesState, StateGraph

from schemas import SyncChatRequest

CHECKPOINT_PATH = Path(__file__).resolve().parents[1] / "data" / "lesson_27_checkpoints.sqlite"


def _build_builder(model: Any) -> StateGraph:
    """创建一个最小对话图；Checkpointer 在外部注入。"""

    def call_model(state: MessagesState):
        response = model.invoke(
            [
                SystemMessage(
                    content="你是 LangChain 学习助手，请结合已有对话，简洁回答用户问题。"
                ),
                *state["messages"],
            ]
        )
        return {"messages": [response]}

    builder = StateGraph(MessagesState)
    builder.add_node("chat", call_model)
    builder.add_edge(START, "chat")
    builder.add_edge("chat", END)
    return builder


def build_sqlite_graph(model: Any, checkpointer: SqliteSaver):
    """把同一个图编译成使用 SQLite 的应用。"""

    return _build_builder(model).compile(checkpointer=checkpointer)


def run(model: Any, request: SyncChatRequest) -> None:
    """分两次打开 SQLite，证明同一个 thread_id 可以恢复历史消息。"""

    print("\n=== 第 27 步：SQLite 持久化 Checkpointer ===")
    CHECKPOINT_PATH.parent.mkdir(parents=True, exist_ok=True)
    thread_id = "lesson-27-persistent-thread"
    config = {"configurable": {"thread_id": thread_id}}

    with SqliteSaver.from_conn_string(str(CHECKPOINT_PATH)) as checkpointer:
        graph = build_sqlite_graph(model, checkpointer)
        first_state = graph.invoke(
            {"messages": [HumanMessage(content=request.question)]},
            config,
        )
        print(f"第一次运行后的消息数: {len(first_state['messages'])}")
        print(f"SQLite 文件: {CHECKPOINT_PATH}")

    print("关闭图和数据库连接，模拟程序退出。")

    with SqliteSaver.from_conn_string(str(CHECKPOINT_PATH)) as checkpointer:
        graph = build_sqlite_graph(model, checkpointer)
        second_state = graph.invoke(
            {
                "messages": [
                    HumanMessage(content="请用一句话总结我们刚才的学习重点。")
                ]
            },
            config,
        )
        restored_state = graph.get_state(config)
        print(f"重新打开后的消息数: {len(second_state['messages'])}")
        print(f"get_state 看到的消息数: {len(restored_state.values['messages'])}")
        print(f"模型回答: {second_state['messages'][-1].content}")
