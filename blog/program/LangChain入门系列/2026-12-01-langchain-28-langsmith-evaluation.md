---
slug: /langchain/lesson-28-langsmith-evaluation
title: "LangChain入门: 28 用 LangSmith 做追踪和评估"
date: 2026-12-01
authors: peterlee
tags: [LangChain, LangSmith, AI, Agent, 评估, 可观测性]
keywords: [LangChain入门, LangSmith, LANGSMITH_TRACING, LLM评估, 回归测试, traceable]
description: "从零理解 LangSmith 追踪、标签、元数据和本地评估，建立 Agent 的质量回归习惯。"
---

第 24 步我们在终端打印了 Agent 的节点更新。

<!-- truncate -->

对应代码：[lesson_28_langsmith_evaluation.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_28_langsmith_evaluation.py)。

这能帮助我们学习流程，但真实项目还需要回答：

- 哪一次模型调用最慢？
- 哪个工具最容易报错？
- 新 Prompt 是否让回答质量下降？
- 发布新版本后，旧问题还能不能答对？
- 用户请求经过了哪些节点和工具？

这类问题属于“可观测性”和“评估”。

第 28 步学习 LangSmith 的两个核心方向：

1. 追踪：记录一次调用的输入、输出、耗时和上下文；
2. 评估：用一组测试样例检查新版本是否变差。

## 一、日志、追踪和评估不是一回事

### 日志

日志是程序主动打印的文字：

```python
print("工具开始执行")
print("工具执行完成")
```

它简单，但通常缺少完整的调用关系。

### 追踪

追踪会把一次请求拆成一棵调用树：

```text
用户请求
  └── Agent
      ├── Prompt
      ├── Model
      ├── Tool
      └── Model
```

你可以看到每一步的输入、输出、耗时和错误。

### 评估

评估关心“结果好不好”：

```text
问题：什么是 Runnable？
回答：是否包含 Runnable 和链？
结果：通过
```

追踪回答“程序怎么运行”，评估回答“运行结果是否合格”。

## 二、LangSmith 配置

如果要把运行记录发送到 LangSmith，可以在 .env 中配置：

```ini
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=你的_langsmith_key
LANGSMITH_PROJECT=langchain-study
```

旧版本项目也可能使用：

```ini
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=你的_langsmith_key
LANGCHAIN_PROJECT=langchain-study
```

本项目不会把 Key 写入代码，也不会强制要求你配置 LangSmith。没有 Key 时，第 28 步仍然会运行本地评估。

安全注意事项：

- .env 不要提交到 Git；
- 不要把 API Key 写进文章代码；
- 生产环境使用环境变量或密钥管理服务；
- 追踪内容可能包含用户输入，发送前要考虑隐私脱敏。

## 三、给调用加标签和元数据

LangChain Runnable 支持 RunnableConfig：

```python
from langchain_core.runnables import RunnableConfig

answer = chain.invoke(
    {
        "role": "LangChain 入门老师",
        "question": question,
    },
    config=RunnableConfig(
        tags=["lesson-28", "evaluation"],
        metadata={
            "lesson": 28,
            "source": "local-test-cases",
        },
    ),
)
```

标签适合筛选，元数据适合记录结构化信息。不要把密码、身份证号、完整支付信息等敏感数据放进标签或元数据。

## 四、用 traceable 标记自己的函数

LangSmith 提供 traceable 装饰器：

```python
from langsmith import traceable

@traceable(
    name="lesson-28-local-evaluation",
    run_type="chain",
)
def answer_question(chain, question):
    return chain.invoke(question)
```

这样自己的业务函数也能在追踪中有一个清晰的名字。但 traceable 只负责追踪，不负责判断回答是否正确；正确性需要单独写评估器。

## 五、最简单的本地评估器

学习阶段可以先不用另一个大模型当裁判，写一个确定性的规则：

```python
def evaluate_answer(
    answer: str,
    required_keywords: tuple[str, ...],
) -> bool:
    return all(
        keyword.lower() in answer.lower()
        for keyword in required_keywords
    )
```

测试数据：

```python
TEST_CASES = [
    {
        "question": "什么是 LangChain 的 Runnable？",
        "required_keywords": ("Runnable", "链"),
    },
    {
        "question": "LangGraph 的节点和边分别负责什么？",
        "required_keywords": ("节点", "边"),
    },
]
```

这种方法虽然简单，却已经很有价值，因为它能在改 Prompt 或升级模型后自动做回归检查。

## 六、为什么要准备测试集

如果每次只手动问一个问题，你很容易产生错觉：“刚才回答得不错，所以新版本应该没问题。”

但新版本可能在这些方面退化：

- 旧问题答错；
- 回答过于简短；
- RAG 不再引用资料；
- 工具调用参数格式改变；
- 安全拒答失效；
- 延迟增加；
- Token 消耗增加。

因此应准备固定测试问题，覆盖基础概念、边界问题、历史失败问题、安全问题、工具调用问题和 RAG 引用问题。

## 七、LLM-as-a-Judge 是什么

关键词匹配适合检查明确格式，但不适合判断回答是否真正解释清楚、是否与参考答案语义一致、语气是否适合初学者。

这时可以让另一个模型作为裁判，也就是 LLM-as-a-Judge。可以要求裁判输出：

```json
{
  "score": 1,
  "reason": "回答覆盖了 Runnable 的定义和可组合性"
}
```

但它也不是绝对可靠。裁判模型可能有偏差，Prompt 不清晰会导致评分不稳定，还需要人工抽查。

比较稳妥的方式是：

```text
确定性规则 + LLM 评分 + 人工抽查
```

## 八、第 28 步如何运行

```bash
uv run python main.py --step 28 \
  --question "请解释 Runnable 和 RunnableSequence 的区别"
```

没有 LangSmith Key 时会看到类似：

```text
追踪状态: 未启用远程追踪，将只运行本地评估
评估样例 1: 通过
评估样例 2: 通过
本地评估结果: 3/3 通过
```

配置好 LangSmith 后，同样的代码会额外生成追踪记录。这样你既可以在终端看到评估结果，也可以在 LangSmith 项目中查看调用细节。

## 九、如何设计更好的评估指标

不要只记录一个总分，可以拆成多个指标：

| 指标 | 检查内容 |
| --- | --- |
| correctness | 事实是否正确 |
| relevance | 是否回答了问题 |
| completeness | 是否覆盖关键点 |
| format | 是否满足输出格式 |
| safety | 是否拒绝危险请求 |
| latency | 是否超过时间预算 |

RAG 应用至少可以检查：

- 回答是否包含参考资料中的关键事实；
- 是否没有编造资料中不存在的内容；
- 引用的文档是否真的被检索到。

## 十、本步小结

第 24 步让你“看见 Agent 怎么运行”。

第 28 步让你进一步回答：

```text
它是怎么运行的？
运行得快不快？
回答质量怎么样？
新版本有没有退化？
```

一个可维护的 LLM 应用，不能只靠“感觉回答不错”，而应该保留追踪数据和固定评估样例。

