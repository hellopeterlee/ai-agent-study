---
slug: /langchain/lesson-64-long-term-memory
title: "LangChain入门: 64 PostgreSQL跨会话长期记忆"
date: 2026-12-01
authors: peterlee
tags: [LangChain, LangGraph, 记忆, PostgreSQL, 多租户]
keywords: [LangChain入门, 长期记忆, PostgreSQL, Checkpointer, Store, 多租户隔离]
description: "理解短期 Checkpointer 和长期记忆的区别，并用 PostgreSQL 保存跨会话、带租户边界的用户记忆。"
---

前面的课程已经使用 PostgreSQL 保存 LangGraph 的检查点，但检查点保存的是“某一次图运行到了哪里”。

如果我们想记住用户的学习目标、偏好或企业配置，就需要长期记忆。

<!-- truncate -->

对应代码：[lesson_64_long_term_memory.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_64_long_term_memory.py)。

## 一、短期记忆和长期记忆

可以这样区分：

- Checkpointer：保存当前线程的图状态；
- 长期 Store：保存跨线程、跨会话仍然需要的数据。

例如用户第一次说“我正在学习 LangGraph”，下次开启新会话时，Agent 仍然应该能够读取这条信息。

## 二、定义记忆记录

```python
@dataclass(frozen=True)
class MemoryRecord:
    tenant_id: str
    user_id: str
    memory_key: str
    content: str
```

这里的三个标识很重要：

- ```tenant_id```：属于哪个租户；
- ```user_id```：属于哪个用户；
- ```memory_key```：记忆的业务名称。

不能只用 ```memory_key``` 做主键，否则不同用户的 ```goal``` 会互相覆盖。

## 三、使用 PostgreSQL 保存

第 64 课创建如下表：

```sql
CREATE TABLE langchain_lesson64_memories (
    tenant_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    memory_key TEXT NOT NULL,
    content TEXT NOT NULL,
    PRIMARY KEY (tenant_id, user_id, memory_key)
);
```

写入时使用 ```ON CONFLICT``` 更新已有记忆：

```python
INSERT INTO langchain_lesson64_memories
    (tenant_id, user_id, memory_key, content)
VALUES (%s, %s, %s, %s)
ON CONFLICT (tenant_id, user_id, memory_key)
DO UPDATE SET content = EXCLUDED.content
```

这样重复保存同一条记忆不会产生重复行。

## 四、为什么租户边界必须进入查询

读取记忆时，查询条件同时包含租户和用户：

```python
SELECT tenant_id, user_id, memory_key, content
FROM langchain_lesson64_memories
WHERE tenant_id = %s
  AND user_id = %s
  AND memory_key = %s
```

“不要读取其他租户数据”不能只写在 Prompt 中。真正的隔离要落在数据库查询、向量库 metadata、Redis key 和授权层。

## 五、运行示例

```bash
uv run python main.py --step 64 --question "我的学习目标是掌握 LangGraph"
```

典型输出：

```text
长期记忆后端: ServBay PostgreSQL
跨会话恢复: 我的学习目标是掌握 LangGraph
```

如果 PostgreSQL 暂时不可用，课程会回退到内存实现，方便离线学习；正式服务则应该把数据库不可用记录为告警。

## 六、本步小结

长期记忆不是简单地把全部聊天记录永久保存，而是把真正有业务价值的信息提取成结构化记录，并明确租户、用户、生命周期和权限。

第 64 课代码位于 ```lessons/lesson_64_long_term_memory.py```。

