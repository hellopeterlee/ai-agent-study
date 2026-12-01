"""各课复用的 LangChain 链和 LangGraph 组装逻辑。"""

from collections.abc import Callable
from typing import Any

from langchain_core.messages import SystemMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import (
    RunnableLambda,
    RunnableParallel,
    RunnablePassthrough,
)
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph

from knowledge import format_documents, retrieve_documents
from prompts import (
    build_history_rag_prompt,
    build_prompt,
    build_question_rewrite_prompt,
    build_rag_prompt,
    build_study_note_prompt,
)
from schemas import StudyNote


def print_result(result: Any) -> None:
    """打印 LangChain 返回值，顺便观察它到底是什么类型。"""

    print(f"返回类型: {type(result).__name__}")
    if hasattr(result, "content"):
        print(f"模型回答: {result.content}")
    else:
        print(f"模型回答: {result}")


def build_chain(model: Any):
    """组装可复用的 LCEL 链。"""

    return build_prompt() | model | StrOutputParser()


def _normalize_question(question: str) -> str:
    """清理问题两端的空白，作为本地 Runnable 分支。"""

    return question.strip()


def _count_question_characters(question: str) -> int:
    """统计问题长度，观察 RunnableLambda 如何转换数据。"""

    return len(question)


def _to_prompt_input(question: str) -> dict[str, str]:
    """把字符串转换成 Prompt 模板需要的字典。"""

    return {"role": "LangChain 入门老师", "question": question}


def build_parallel_chain(model: Any):
    """让一个问题同时经过本地处理分支和模型回答分支。"""

    return RunnableParallel(
        original_question=RunnablePassthrough(),
        normalized_question=RunnableLambda(_normalize_question),
        question_length=RunnableLambda(_count_question_characters),
        answer=RunnableLambda(_to_prompt_input) | build_chain(model),
    )


def build_study_note_chain(model: Any):
    """创建一个返回 StudyNote 而不是普通字符串的链。"""

    return build_study_note_prompt() | model.with_structured_output(StudyNote)


def build_conversation_graph(model: Any):
    """创建一个使用内存 Checkpointer 保存消息状态的 LangGraph。"""

    def call_model(state: MessagesState):
        messages = [
            SystemMessage(
                content="你是一位耐心的 LangChain 老师，请结合当前对话历史回答问题。"
            ),
            *state["messages"],
        ]
        response = model.invoke(messages)
        return {"messages": [response]}

    graph = StateGraph(MessagesState)
    graph.add_node("chat", call_model)
    graph.add_edge(START, "chat")
    graph.add_edge("chat", END)
    return graph.compile(checkpointer=InMemorySaver())


def _retrieve_context(question: str) -> str:
    """把问题交给关键词检索器，并整理成 Prompt 上下文。"""

    return format_documents(retrieve_documents(question))


def build_rag_chain(model: Any):
    """创建最小 RAG 链：检索资料后再交给模型回答。"""

    retrieve_context = RunnableLambda(_retrieve_context)
    return (
        RunnableParallel(
            context=retrieve_context,
            question=RunnablePassthrough(),
        )
        | build_rag_prompt()
        | model
        | StrOutputParser()
    )


def build_vector_rag_chain(model: Any, vector_store: Any):
    """创建使用向量相似度检索的 RAG 链。"""

    def retrieve_context(question: str) -> str:
        documents = vector_store.similarity_search(question, k=2)
        return format_documents(documents)

    return (
        RunnableParallel(
            context=RunnableLambda(retrieve_context),
            question=RunnablePassthrough(),
        )
        | build_rag_prompt()
        | model
        | StrOutputParser()
    )


def build_retriever_rag_chain(
    model: Any,
    retriever: Any,
    formatter: Callable[[list[Any]], str] = format_documents,
    prompt: Any | None = None,
):
    """创建使用 Retriever 的 RAG 链。"""

    def retrieve_context(question: str) -> str:
        documents = retriever.invoke(question)
        return formatter(documents)

    return (
        RunnableParallel(
            context=RunnableLambda(retrieve_context),
            question=RunnablePassthrough(),
        )
        | (prompt or build_rag_prompt())
        | model
        | StrOutputParser()
    )


def rewrite_question_for_retrieval(
    model: Any,
    question: str,
    chat_history: list[Any],
) -> str:
    """根据聊天历史把当前问题改写成独立问题。"""

    if not chat_history:
        return question

    return (build_question_rewrite_prompt() | model | StrOutputParser()).invoke(
        {
            "chat_history": chat_history,
            "question": question,
        }
    )


def prepare_history_aware_rag_input(
    model: Any,
    retriever: Any,
    question: str,
    chat_history: list[Any],
) -> dict[str, Any]:
    """改写问题、检索资料，并准备历史 RAG Prompt 的输入。"""

    standalone_question = rewrite_question_for_retrieval(
        model,
        question,
        chat_history,
    )
    documents = retriever.invoke(standalone_question)
    return {
        "chat_history": chat_history,
        "question": question,
        "standalone_question": standalone_question,
        "context": format_documents(documents),
    }


def build_history_aware_answer_chain(model: Any):
    """创建使用聊天历史和检索资料回答问题的链。"""

    return build_history_rag_prompt() | model | StrOutputParser()
