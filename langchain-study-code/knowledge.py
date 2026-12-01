"""RAG 练习使用的本地知识库、文档切分和格式化工具。"""

import re

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

KNOWLEDGE_BASE = [
    Document(
        page_content=(
            "RunnableLambda 可以把普通 Python 函数包装成 Runnable，"
            "适合做数据清洗、格式转换和业务逻辑处理。"
        ),
        metadata={"source": "runnable.md", "topic": "runnable", "level": "beginner"},
    ),
    Document(
        page_content=(
            "RunnableParallel 会把同一个输入同时交给多个 Runnable 分支，"
            "最后返回一个包含各分支结果的字典。"
        ),
        metadata={"source": "runnable.md", "topic": "runnable", "level": "beginner"},
    ),
    Document(
        page_content=(
            "LangGraph 使用 StateGraph、节点和边编排有状态工作流。"
            "MessagesState 可以保存消息列表，Checkpointer 可以按 thread_id 保存状态。"
        ),
        metadata={"source": "langgraph.md", "topic": "langgraph", "level": "intermediate"},
    ),
    Document(
        page_content=(
            "结构化输出可以使用 model.with_structured_output(PydanticModel)，"
            "让模型按照字段、类型和校验规则返回对象。"
        ),
        metadata={
            "source": "structured-output.md",
            "topic": "structured-output",
            "level": "beginner",
        },
    ),
]

TOKEN_PATTERN = re.compile(r"[A-Za-z_][A-Za-z_0-9]*|[\u4e00-\u9fff]{2,}")


def tokenize_terms(text: str) -> set[str]:
    """提取英文单词和连续中文片段，作为最小检索特征。"""

    return {term.lower() for term in TOKEN_PATTERN.findall(text)}


def retrieve_documents(question: str, limit: int = 2) -> list[Document]:
    """按关键词重合数量返回最相关的本地文档。"""

    question_terms = tokenize_terms(question)
    scored_documents = [
        (
            sum(term in document.page_content.lower() for term in question_terms),
            index,
            document,
        )
        for index, document in enumerate(KNOWLEDGE_BASE)
    ]
    scored_documents.sort(key=lambda item: (-item[0], item[1]))

    matched_documents = [
        document for score, _, document in scored_documents if score > 0
    ]
    return (matched_documents or KNOWLEDGE_BASE)[:limit]


def format_documents(documents: list[Document]) -> str:
    """把检索结果整理成可以放入 Prompt 的上下文。"""

    return "\n\n".join(
        f"[来源：{document.metadata['source']}]\n{document.page_content}"
        for document in documents
    )


def format_documents_with_metadata(documents: list[Document]) -> str:
    """把文档内容、来源和元数据一起整理成 Prompt 上下文。"""

    return "\n\n".join(
        (
            f"[来源：{document.metadata.get('source', '未知')}]"
            f"[主题：{document.metadata.get('topic', '未知')}]"
            f"[难度：{document.metadata.get('level', '未知')}]\n"
            f"{document.page_content}"
        )
        for document in documents
    )


def split_documents(
    chunk_size: int = 45,
    chunk_overlap: int = 8,
) -> list[Document]:
    """把知识库文档切成带来源元数据的 Chunk。"""

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", "。", "，", " ", ""],
        add_start_index=True,
    )
    chunks = splitter.split_documents(KNOWLEDGE_BASE)
    return [
        chunk
        for chunk in chunks
        if chunk.page_content.strip(" \t\r\n，。；：、！？,.!?")
    ]
