---
slug: /langchain/lesson-62-enterprise-knowledge-agent
title: "LangChain入门: 62 企业级知识库 Agent 与引用"
date: 2026-12-01
authors: peterlee
tags: [LangChain, Agent, RAG, 企业应用, 引用]
keywords: [LangChain入门, 企业知识库, RAG引用, 多租户, Grounded Answer]
description: "学习把检索、租户边界、引用和答案可信度组合成一个可测试的企业级知识库 Agent。"
---

普通 RAG 能“找到资料并生成答案”，企业级 RAG 还要回答三个问题：

1. 资料来自哪里？
2. 这个答案是否真的有资料支持？
3. 不同租户的数据是否会串在一起？

第 62 课把检索结果、引用和 grounded 状态封装成一个小型服务。

<!-- truncate -->

对应代码：[lesson_62_enterprise_knowledge_agent.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_62_enterprise_knowledge_agent.py)。

## 一、答案不应该只有一段文字

如果服务只返回：

```text
LangGraph 是一个图编排框架。
```

用户无法知道这句话来自哪份资料，也无法判断回答是不是模型自己猜的。

因此定义结构化答案：

```python
@dataclass(frozen=True)
class KnowledgeAnswer:
    answer: str
    citations: tuple[str, ...]
    grounded: bool
```

三个字段的含义是：

- ```answer```：给用户看的回答；
- ```citations```：使用过的资料来源；
- ```grounded```：是否有检索内容和引用支撑。

这和第 7 课学习的结构化输出是同一个思路：让程序处理字段，而不是解析一段不稳定的自然语言。

## 二、把检索和引用放在一起

核心服务：

```python
class EnterpriseKnowledgeAgent:
    def answer(self, tenant_id: str, question: str) -> KnowledgeAnswer:
        if not tenant_id.strip():
            raise ValueError("tenant_id 不能为空")

        documents = retrieve_documents(question)
        citations = tuple(
            str(document.metadata.get("source", "unknown"))
            for document in documents
        )
        context = "；".join(
            document.page_content for document in documents
        )

        return KnowledgeAnswer(
            answer=f"根据资料：{context}",
            citations=citations,
            grounded=bool(context and citations),
        )
```

这里的 ```tenant_id``` 先做非空校验。真实项目中还应该用它过滤检索范围，例如：

```python
documents = retrieve_documents(
    question=question,
    filters={"tenant_id": tenant_id},
)
```

本课的知识库函数是教学实现，返回项目里已有的 LangChain 学习资料。

## 三、什么是 grounded

```grounded=True``` 表示当前回答至少满足：

- 检索到了内容；
- 检索内容存在来源标识；
- 回答是根据这些内容组装的。

它不等于“答案百分之百正确”。生产环境还要增加：

- 引用内容与答案的相关性评估；
- 引用覆盖率；
- 事实一致性检查；
- 低置信度时转人工；
- 没有资料时明确拒答。

如果没有找到资料，不应该硬编答案：

```python
if not documents:
    return KnowledgeAnswer(
        answer="知识库中没有找到足够资料。",
        citations=(),
        grounded=False,
    )
```

## 四、引用为什么很重要

引用让用户可以追溯答案，也让工程师可以定位问题。

例如本课运行后会看到类似结果：

```text
引用: ['runnable.md', 'runnable.md'] | grounded=True
```

同一个来源出现多次，说明多个检索片段来自同一文件。生产环境可以进一步去重，并记录：

- 文件名；
- 文档版本；
- 页码或段落；
- 向量检索分数；
- 更新时间。

## 五、租户边界不能只靠提示词

不能只在提示词里写“不要读取其他租户的数据”。真正的隔离必须发生在检索层和数据层：

- 查询时带上 tenant_id；
- PostgreSQL 表增加租户字段；
- 向量库 metadata 增加 tenant_id；
- Redis key 包含 tenant_id；
- 管理接口再次校验权限。

提示词是行为约束，数据库过滤才是边界控制。

## 六、运行示例

```bash
uv run python main.py --step 62 --question "什么是 RunnableParallel"
```

代码位于 ```lessons/lesson_62_enterprise_knowledge_agent.py```。你可以尝试传入一个知识库没有覆盖的问题，观察如何扩展“无资料拒答”分支。

## 七、本步小结

企业级 RAG 的关键不是简单地“接一个向量数据库”，而是把检索范围、租户隔离、引用和可验证状态一起设计。第 62 课是从 Demo RAG 走向可审计知识服务的重要一步。

