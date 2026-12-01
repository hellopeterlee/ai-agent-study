---
slug: /langchain/lesson-39-api-hardening
title: "LangChain入门: 39 为 Agent API 增加限流和错误处理"
date: 2026-12-01
authors: peterlee
tags: [LangChain, FastAPI, AI, Agent, API, 限流]
keywords: [LangChain入门, FastAPI限流, RateLimiter, HTTP 429, 输入校验, 错误响应]
description: "为 Agent HTTP 接口增加输入长度校验、滑动窗口限流和统一错误响应，理解生产 API 的基本防护。"
---

第 35 步我们把 Agent 暴露成了 FastAPI 流式接口。

但一个能访问的 API，不等于一个适合生产的 API。

第 39 步增加三类基础防护：

- 输入长度和格式校验；
- 滑动窗口限流；
- 统一的错误响应。

<!-- truncate -->

对应代码：[lesson_39_api_hardening.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_39_api_hardening.py)。

## 一、为什么 API 需要防护

如果没有限制，客户端可能发送空问题、超长 Prompt、短时间重复请求，触发大量模型调用，并把内部异常暴露给用户。

所以 API 边界应该先做确定性检查，再进入模型逻辑。

## 二、使用 Pydantic 校验输入

```python
class ApiChatRequest(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=2_000,
    )
```

好处是错误在进入模型之前就被发现。空问题会得到 422，超长问题也会被拒绝，避免浪费模型调用。

## 三、滑动窗口限流

本课使用一个简单的滑动窗口：

```python
class RateLimiter:
    def allow(self, key, now=None):
        current_time = time.monotonic()
        records = self._requests[key]

        while records and (
            current_time - records[0]
            >= self.window_seconds
        ):
            records.popleft()

        if len(records) >= self.max_requests:
            return False

        records.append(current_time)
        return True
```

比如 60 秒内最多允许 5 次：

```text
第 1 次：允许
第 2 次：允许
...
第 5 次：允许
第 6 次：拒绝
```

真实多实例服务不能只把记录放在进程内存里，应使用 Redis 或其他共享存储。

## 四、返回 HTTP 429

```python
if not limiter.allow(x_client_id):
    raise HTTPException(
        status_code=429,
        detail="请求过于频繁，请稍后再试",
    )
```

客户端看到 429 后，可以根据 Retry-After 等信息稍后重试。

## 五、不要暴露内部异常

模型服务失败时，内部可能有完整堆栈、请求地址和服务细节。

API 边界应该转换成稳定的响应：

```python
try:
    answer = build_chain(model).invoke(input_data)
except Exception as exc:
    raise HTTPException(
        status_code=502,
        detail="模型服务暂时不可用",
    ) from exc
```

日志系统可以记录详细异常，但接口只返回用户需要知道的信息。

## 六、运行和测试

启动：

```bash
uv run uvicorn lessons.lesson_39_api_hardening:app --reload
```

请求：

```bash
curl -X POST http://127.0.0.1:8000/lessons/39/chat \
  -H "Content-Type: application/json" \
  -H "X-Client-Id: demo" \
  -d '{"question":"什么是 LangGraph？"}'
```

测试时可以注入 FakeListChatModel，不需要真实 API Key。

## 七、本步小结

一个 Agent API 至少应该形成这条边界：

```text
输入校验
  ↓
身份识别
  ↓
限流
  ↓
预算控制
  ↓
模型和工具
  ↓
统一错误响应
```

模型只是 API 内部的一步，不能代替 API 层的安全和稳定性设计。

