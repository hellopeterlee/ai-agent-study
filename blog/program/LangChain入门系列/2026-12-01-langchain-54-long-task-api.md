---
slug: /langchain/lesson-54-long-task-api
title: "LangChain入门: 54 用 Init/Step/Poll/Cancel 设计长任务 API"
date: 2026-12-01
authors: peterlee
tags: [LangChain, FastAPI, Agent, 长任务, API设计]
keywords: [LangChain入门, Init Step Poll Cancel, FastAPI长任务, 任务状态, 异步任务]
description: "把长时间运行的 Agent 拆成初始化、推进、查询和取消四个接口，避免 HTTP 请求一直等待。"
---

报告生成、批量 RAG 和人工审批都可能运行很久。

第 54 步用 Init/Step/Poll/Cancel 设计一套适合长任务的 API。

<!-- truncate -->

对应代码：[lesson_54_long_task_api.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_54_long_task_api.py)。

## 一、为什么不能让请求一直等待

不推荐：

```text
POST /generate-report
请求连接一直等待 10 分钟
```

更好的方式：

```text
POST /tasks              Init
POST /tasks/{id}/step    Step
GET  /tasks/{id}         Poll
POST /tasks/{id}/cancel  Cancel
```

Init 立即返回 task_id，客户端通过 Poll 查询进度。

## 二、任务状态

第 54 课使用：

```python
@dataclass
class LongTask:
    task_id: str
    question: str
    status: str = "queued"
    step: int = 0
    total_steps: int = 3
    result: str | None = None
```

状态变化：

```text
queued → running → completed
             ↓
          cancelled
```

## 三、Init 接口

```python
@app.post("/lessons/54/tasks", status_code=202)
def init_task(payload: TaskRequest):
    return serialize(manager.init(payload.question))
```

202 表示任务已经接受，但还没有完成。

## 四、Step 接口

Step 一次只推进一小段工作：

```python
@app.post("/lessons/54/tasks/{task_id}/step")
def run_step(task_id: str):
    return serialize(manager.step(task_id))
```

真实系统中，Step 通常由 Worker 调用，而不是由浏览器直接调用。

## 五、Poll 接口

```python
@app.get("/lessons/54/tasks/{task_id}")
def poll_task(task_id: str):
    return serialize(manager.get(task_id))
```

客户端可以每隔几秒轮询：

```text
queued
  ↓
running  20%
  ↓
running  70%
  ↓
completed
```

查询接口必须返回稳定的数据结构，方便前端显示进度。

## 六、Cancel 接口

取消不等于强制杀死 Python 线程。

通常需要：

1. 把状态改成 cancelling；
2. Worker 检查取消标记；
3. 停止后续模型和工具调用；
4. 最后更新为 cancelled。

第 54 课使用简化版，直接把任务状态改为 cancelled。

## 七、错误处理

任务不存在返回 404：

```python
try:
    return serialize(manager.get(task_id))
except KeyError as exc:
    raise HTTPException(
        status_code=404,
        detail="任务不存在",
    ) from exc
```

生产环境还要增加：

- 任务过期；
- 权限校验；
- 租户隔离；
- 幂等键；
- 最大执行时间；
- 失败重试。

## 八、本步运行

```bash
uv run python main.py --step 54 --question "生成一份长报告"
```

也可以启动 FastAPI：

```bash
uv run uvicorn lessons.lesson_54_long_task_api:app --reload
```

然后：

```bash
curl -X POST http://127.0.0.1:8000/lessons/54/tasks \
  -H 'Content-Type: application/json' \
  -d '{"question":"生成报告"}'
```

## 九、本步小结

长任务 API 的核心不是某一个框架，而是明确的生命周期：

```text
创建 → 推进 → 查询 → 完成/失败/取消
```

下一步会学习多个任务的优先级、并发上限和超时控制。

