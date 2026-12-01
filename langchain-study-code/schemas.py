"""命令行输入和模型输出的数据结构。"""

from pydantic import BaseModel, Field


class SyncChatRequest(BaseModel):
    """命令行聊天请求，先用 Pydantic 练习输入校验。"""

    question: str = Field(
        default="给我讲一个和程序员有关的笑话",
        min_length=1,
        description="发送给模型的问题",
    )


class StudyNote(BaseModel):
    """第 7 步要求模型返回的结构化学习笔记。"""

    title: str = Field(description="学习笔记标题")
    summary: str = Field(description="用初学者能理解的方式总结主题")
    keywords: list[str] = Field(
        min_length=1,
        max_length=5,
        description="与主题相关的关键词，最多 5 个",
    )
    difficulty: int = Field(
        ge=1,
        le=5,
        description="学习难度，1 最简单，5 最难",
    )
