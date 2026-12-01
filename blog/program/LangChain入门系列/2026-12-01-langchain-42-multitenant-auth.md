---
slug: /langchain/lesson-42-multitenant-auth
title: "LangChain入门: 42 实现多租户认证和权限隔离"
date: 2026-12-01
authors: peterlee
tags: [LangChain, FastAPI, Agent, 多租户, 权限]
keywords: [LangChain入门, 多租户, API Key, TenantContext, 权限隔离, thread_id]
description: "为 Agent API 增加租户上下文、身份认证、权限检查和会话隔离，避免不同用户共享记忆。"
---

一个 Agent 服务一旦被多个客户使用，就必须回答：

- 这个请求属于谁？
- 这个用户属于哪个租户？
- 他能调用哪些工具？
- 他的会话能不能看到别人的历史？

第 42 步学习多租户基础：

- API Key 映射租户上下文；
- 通过 scope 判断权限；
- 将 tenant_id 和 user_id 放入 thread_id；
- 防止不同租户共享会话状态。

<!-- truncate -->

对应代码：[lesson_42_multitenant_auth.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_42_multitenant_auth.py)。

## 一、什么是多租户

多租户表示一套应用服务多个客户，但客户之间的数据必须隔离：

```text
租户 A
  ├── 用户 A1
  └── 用户 A2

租户 B
  ├── 用户 B1
  └── 用户 B2
```

租户 A 不能读取租户 B 的消息、文档、工具结果和评估数据。

## 二、认证和授权不是一回事

认证回答“你是谁”，授权回答“你能做什么”。

本课用 API Key 模拟认证：

```python
@dataclass(frozen=True)
class TenantContext:
    tenant_id: str
    user_id: str
    scopes: frozenset[str]
```

认证成功后，还要检查 scope：

```python
if "chat" not in context.scopes:
    raise HTTPException(
        status_code=403,
        detail="没有 chat 权限",
    )
```

## 三、thread_id 必须带租户信息

错误写法：

```python
thread_id = conversation_id
```

如果两个租户都使用 conversation-1，就可能共享状态。

更安全的写法：

```python
thread_id = f"{tenant_id}:{user_id}:{conversation_id}"
```

在数据库层还应该增加 tenant_id 条件，不能只依赖字符串拼接。

## 四、工具权限也要隔离

不同租户可能购买了不同能力：

```text
基础版：只能查询知识库
专业版：可以调用报表工具
管理员：可以执行审批操作
```

权限判断应该发生在工具执行前，而不是只写在 Prompt 里。

## 五、本步小结

多租户 Agent 至少要隔离用户身份、会话状态、RAG 文档、工具权限、任务队列、日志和评估数据。

```text
身份来自认证系统
权限来自授权系统
数据访问必须带租户边界
```

