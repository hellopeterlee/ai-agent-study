---
slug: /langchain/lesson-05-stream
title: "LangChain入门: 05 流式输出与用户体验"
date: 2026-11-30
authors: peterlee
tags: [LangChain, AI, Python]
keywords: [LangChain入门, stream, 流式输出, 用户体验]
description: "理解 stream 方法，让模型回答逐步返回，而不是等待完整结果。"
---

如果模型回答很长，用户可能要等待几秒甚至更久。流式输出可以让模型生成一部分就立即显示一部分，用户会感觉系统开始工作了。

<!-- truncate -->

对应代码：[lesson_05_stream.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_05_stream.py)。

## 一、普通调用和流式调用

普通调用：

```python
answer = chain.invoke(input_data)
print(answer)
```

必须等模型完整生成后，`invoke` 才会返回。

流式调用：

```python
for chunk in chain.stream(input_data):
    print(chunk, end="", flush=True)
```

模型生成一个片段，就打印一个片段。

## 二、本项目中的代码

```python
def run(model, request):
    chain = build_chain(model)

    print("模型回答: ", end="", flush=True)
    for chunk in chain.stream(
        {
            "role": "LangChain 入门老师",
            "question": request.question,
        }
    ):
        print(chunk, end="", flush=True)
    print()
```

这里有两个容易忽略的参数：

```python
end=""
```

表示打印后不要自动换行。

```python
flush=True
```

表示立即刷新输出缓冲区，让内容马上出现在终端。

## 三、为什么 `stream` 返回的是片段

一条完整回答可能会被拆成：

```text
"LangChain"
" 是一个"
"用于构建"
"大模型应用的框架。"
```

因此不能假设每个 chunk 都是完整句子。前端通常会把 chunk 追加到已有文本后面：

```javascript
let answer = ''

for await (const chunk of stream) {
  answer += chunk
  render(answer)
}
```

## 四、流式输出适合什么场景

- 聊天窗口
- 长篇文章生成
- 代码解释
- Agent 执行过程展示
- 需要让用户感知到实时响应的应用

不适合流式输出的情况包括：

- 需要完整 JSON 后才能解析
- 需要完整结构化对象
- 需要等全部内容做校验

结构化输出通常更适合使用 `invoke`，而不是直接把半截 JSON 展示给用户。

## 五、`invoke`、`stream` 和 `ainvoke`

```python
chain.invoke(data)       # 同步，得到完整结果
chain.stream(data)       # 同步，逐块返回
await chain.ainvoke(data) # 异步，得到完整结果
```

如果后端是异步 Web 服务，还可以使用 `astream`：

```python
async for chunk in chain.astream(data):
    print(chunk)
```

## 六、运行本课代码

```bash
uv run python main.py --step 5 \
  --question "请详细解释什么是 LangChain。"
```

观察终端，你会看到答案逐步出现，而不是一次性打印。

## 七、初学者常见问题

### chunk 是字符串吗？

在使用 `StrOutputParser` 后，通常是字符串片段。如果直接对模型调用 `stream`，chunk 可能是消息片段对象，需要根据模型适配器处理。

### 流式输出会减少总耗时吗？

通常不会显著减少模型生成的总时间，但会减少用户等待“第一个可见内容”的时间。

下一课我们会学习如何把同一个输入同时交给多个 Runnable 分支。

