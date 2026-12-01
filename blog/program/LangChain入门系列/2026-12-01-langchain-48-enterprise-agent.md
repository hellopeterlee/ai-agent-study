---
slug: /langchain/lesson-48-enterprise-agent
title: "LangChain入门: 48 构建企业级 Agent 综合服务"
date: 2026-12-01
authors: peterlee
tags: [LangChain, FastAPI, LangGraph, Agent, 企业应用, 综合项目]
keywords: [LangChain入门, 企业级Agent, 多租户, Prompt安全, 限流, FastAPI, 综合项目]
description: "把多租户、认证、限流、Prompt Injection 防护和 LangChain 调用组合成一个企业级 Agent 服务骨架。"
---

前面 41–47 步分别学习了任务、权限、RAG、幂等、安全、评估和部署。

第 48 步把这些能力组合成一个企业级 Agent 服务入口。

<!-- truncate -->

对应代码：[lesson_48_enterprise_agent.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_48_enterprise_agent.py)。

## 一、综合服务的请求链路

```text
HTTP 请求
  ↓
API Key 认证
  ↓
租户上下文
  ↓
限流
  ↓
Prompt Injection 检查
  ↓
模型调用
  ↓
统一 JSON 响应
```

每一层都有明确职责，出现问题时也容易定位。

## 二、服务对象

```python
class EnterpriseAgentService:
    def answer(self, context, conversation_id, question):
        if not self.limiter.allow(
            f"{context.tenant_id}:{context.user_id}"
        ):
            raise HTTPException(
                status_code=429,
                detail="请求过于频繁",
            )

        reasons = detect_prompt_injection(question)
        if reasons:
            raise HTTPException(
                status_code=400,
                detail="请求被安全策略拦截",
            )

        return build_chain(model).invoke(...)
```

真实项目还应该把模型、Retriever、工具注册表和 Checkpointer 通过依赖注入传入。

## 三、接口

```text
POST /api/agent/chat
X-API-Key: demo-key-a

{
  "conversation_id": "c1",
  "question": "请解释 LangGraph"
}
```

响应中包含 tenant 隔离后的 thread_id 和模型答案。

## 四、上线前检查

综合服务上线前至少确认：

- pytest 全部通过；
- 离线评估达到阈值；
- 认证和租户隔离通过；
- Prompt Injection 测试通过；
- 限流和预算已启用；
- Checkpointer 可恢复；
- LangSmith 或日志可观测；
- Docker/Nginx 健康检查通过；
- 回滚方案已准备。

## 五、本阶段小结

41–48 的学习重点不是记更多 API，而是建立系统边界：

```text
任务可恢复
身份可验证
数据有隔离
工具可重试但不重复副作用
输入不可信
质量可评估
部署可回滚
```

这就是从 LangChain 学习项目走向企业级 Agent 服务的完整路径。

