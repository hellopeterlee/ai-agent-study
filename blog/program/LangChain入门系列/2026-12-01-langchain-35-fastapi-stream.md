---
slug: /langchain/lesson-35-fastapi-stream
title: "LangChain入门: 35 用 FastAPI 提供流式 Agent 接口"
date: 2026-12-01
authors: peterlee
tags: [LangChain, FastAPI, AI, Agent, SSE, API]
keywords: [LangChain入门, FastAPI, StreamingResponse, Server-Sent Events, SSE, 流式接口]
description: "把 LangChain 的 stream 转换成 FastAPI Server-Sent Events 接口，让前端可以边生成边显示回答。"
---

前面第 5 步学习了 LangChain 的流式输出。

第 35 步把它接到 FastAPI，让浏览器或前端应用可以通过 HTTP 接口边接收边显示模型回答。

<!-- truncate -->

对应代码：[lesson_35_fastapi_stream.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_35_fastapi_stream.py)。

## 一、为什么需要流式接口

普通接口通常要等模型完整回答后才返回：

```text
请求 ───────────────→ 等待
响应 ←─────────────── 完整文本
```

流式接口则是：

```text
请求 ───────────────→
响应 ← 第一块
响应 ← 第二块
响应 ← 第三块
响应 ← 完成
```

用户会更早看到内容，主观等待时间更短。

## 二、Server-Sent Events 是什么

SSE 是服务器向浏览器持续推送事件的一种 HTTP 方式。

每条事件通常是：

```text
data: {"content":"你好"}
```

事件之间用空行分隔：

```text
data: {"content":"第一个片段"}

data: {"content":"第二个片段"}

data: [DONE]
```

浏览器可以使用 EventSource：

```javascript
const source = new EventSource(
  "/lessons/35/stream?question=你好"
)

source.onmessage = (event) => {
  if (event.data === "[DONE]") {
    source.close()
    return
  }

  const data = JSON.parse(event.data)
  output.textContent += data.content
}
```

## 三、把 LangChain chunk 转成 SSE

```python
def stream_answer(model, question):
    chain = build_chain(model)

    for chunk in chain.stream(
        {
            "role": "LangChain 入门老师",
            "question": question,
        }
    ):
        payload = json.dumps(
            {"content": str(chunk)},
            ensure_ascii=False,
        )
        yield f"data: {payload}\n\n"

    yield "data: [DONE]\n\n"
```

LangChain 负责产生 chunk，生成器负责把 chunk 转换成 SSE 文本。

## 四、定义 FastAPI 接口

```python
@app.get("/lessons/35/stream")
def stream_endpoint(
    question: str = Query(
        min_length=1,
        max_length=2_000,
    ),
    model: Any = Depends(get_model),
):
    return StreamingResponse(
        stream_answer(model, question),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
```

几个重要点：

- Query 限制输入长度；
- StreamingResponse 不会等待完整内容；
- text/event-stream 告诉客户端这是 SSE；
- X-Accel-Buffering: no 避免 Nginx 把内容缓存到最后才发送。

## 五、如何启动

项目文件：

```text
lessons/lesson_35_fastapi_stream.py
```

启动：

```bash
uv run uvicorn lessons.lesson_35_fastapi_stream:app --reload
```

请求：

```bash
curl -N --get \
  --data-urlencode "question=请解释 LangGraph" \
  http://127.0.0.1:8000/lessons/35/stream
```

输出：

```text
data: {"content":"LangGraph"}
data: {"content":" 是"}
data: {"content":"..."}
data: [DONE]
```

## 六、测试流式接口

FastAPI 可以使用 TestClient 测试：

```python
app.dependency_overrides[get_model] = (
    lambda: FakeListChatModel(
        responses=["流式回答"]
    )
)

response = TestClient(app).get(
    "/lessons/35/stream",
    params={"question": "你好"},
)

assert response.status_code == 200
assert "[DONE]" in response.text
```

测试时注入假模型，就不需要真实 API Key。

## 七、生产环境还要考虑什么

流式接口还需要补充：

- 用户身份认证；
- 每个用户的并发连接数；
- 请求超时；
- 客户端断开后的任务取消；
- Nginx 和 CDN 缓冲；
- 错误事件格式；
- 连接断开后的日志；
- 敏感内容脱敏。

流式只是传输方式，不会自动解决权限、限流和安全问题。

## 八、本步小结

```text
LangChain stream
  → Python generator
  → FastAPI StreamingResponse
  → SSE
  → 浏览器逐块显示
```

这一步之后，你的 Agent 就不再只能在命令行运行，而是具备了被前端应用调用的接口。

