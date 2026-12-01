"""LangChain Prompt 模板。"""

from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder


def build_prompt() -> ChatPromptTemplate:
    """创建一个可复用的聊天 Prompt。"""

    return ChatPromptTemplate.from_messages(
        [
            ("system", "你是一位{role}，回答要简洁，并给出一个具体例子。"),
            ("human", "请回答这个问题：{question}"),
        ]
    )


def build_study_note_prompt() -> ChatPromptTemplate:
    """创建结构化学习笔记的 Prompt。"""

    return ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "你是一位 LangChain 老师，请把用户提出的主题整理成学习笔记。",
            ),
            (
                "human",
                "主题：{question}\n请提取标题、摘要、关键词和 1 到 5 的学习难度。",
            ),
        ]
    )


def build_rag_prompt() -> ChatPromptTemplate:
    """创建最小 RAG 的上下文问答 Prompt。"""

    return ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "你是一位 LangChain 老师。只能根据提供的资料回答；资料不足时请明确说不知道。",
            ),
            (
                "human",
                "资料：\n{context}\n\n问题：{question}",
            ),
        ]
    )


def build_citation_rag_prompt() -> ChatPromptTemplate:
    """创建要求模型给出资料来源的 RAG Prompt。"""

    return ChatPromptTemplate.from_messages(
        [
            (
                "system",
                (
                    "你是一位 LangChain 老师。只能根据提供的资料回答。"
                    "回答末尾必须列出使用的来源；资料不足时请明确说不知道。"
                ),
            ),
            (
                "human",
                (
                    "资料：\n{context}\n\n问题：{question}\n\n"
                    "请使用以下格式列出来源：\n来源：- 文件名"
                ),
            ),
        ]
    )


def build_question_rewrite_prompt() -> ChatPromptTemplate:
    """创建把带上下文问题改写成独立检索问题的 Prompt。"""

    return ChatPromptTemplate.from_messages(
        [
            (
                "system",
                (
                    "你负责改写检索问题。请结合对话历史，把当前问题改写成一个"
                    "不依赖上下文也能理解的独立问题。只输出改写后的问题，不要回答问题。"
                ),
            ),
            MessagesPlaceholder("chat_history"),
            ("human", "当前问题：{question}"),
        ]
    )


def build_history_rag_prompt() -> ChatPromptTemplate:
    """创建同时包含聊天历史和检索资料的 RAG Prompt。"""

    return ChatPromptTemplate.from_messages(
        [
            (
                "system",
                (
                    "你是一位 LangChain 老师。请结合对话历史，"
                    "只能根据提供的资料回答当前问题。资料不足时请明确说不知道。"
                ),
            ),
            MessagesPlaceholder("chat_history"),
            (
                "human",
                "资料：\n{context}\n\n当前问题：{question}",
            ),
        ]
    )


def build_context_grade_prompt() -> ChatPromptTemplate:
    """创建判断检索资料是否足以回答问题的 Prompt。"""

    return ChatPromptTemplate.from_messages(
        [
            (
                "system",
                (
                    "你是 RAG 资料评估器。请判断提供的资料是否包含回答问题所需的"
                    "关键信息。只能返回结构化判断，不要补充资料之外的知识。"
                ),
            ),
            (
                "human",
                (
                    "问题：{question}\n\n"
                    "资料：\n{context}\n\n"
                    "请判断资料是否足以回答问题。"
                ),
            ),
        ]
    )


def build_rerank_prompt() -> ChatPromptTemplate:
    """创建让模型重新排序候选文档的 Prompt。"""

    return ChatPromptTemplate.from_messages(
        [
            (
                "system",
                (
                    "你是 RAG 文档重排器。请根据问题判断候选资料的相关性，"
                    "返回从最相关到最不相关的文档编号。只能使用候选资料，"
                    "不要回答问题，也不要创造新的编号。"
                ),
            ),
            (
                "human",
                (
                    "问题：{question}\n\n"
                    "候选资料：\n{candidates}\n\n"
                    "请给出最相关的排序结果。"
                ),
            ),
        ]
    )
