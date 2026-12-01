---
slug: /langchain/lesson-60-cost-cache
title: "LangChain入门: 60 缓存、Token预算与成本控制"
date: 2026-12-01
authors: peterlee
tags: [LangChain, Agent, Redis, 缓存, 成本控制]
keywords: [LangChain入门, Redis缓存, Token预算, 模型成本, 响应缓存]
description: "学习给 Agent 增加响应缓存、Token 预算和成本上限，减少重复调用并控制模型费用。"
---

很多 Agent 程序并不是因为模型能力不够而变慢或变贵，而是同一个问题被重复调用了很多次。

第 60 课把三个概念放到一起：

- 用缓存避免重复请求；
- 用 Token 预算限制总用量；
- 用成本预算阻止费用超限。

<!-- truncate -->

对应代码：[lesson_60_cost_cache.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_60_cost_cache.py)。

## 一、为什么要缓存模型回答

假设用户连续两次问：

```text
LangChain 是什么？
LangChain 是什么？
```

如果问题完全相同，第二次再调用模型通常没有必要。缓存可以把第一次结果保存起来，第二次直接读取。

在本课中，缓存有两个实现：

```python
@dataclass
class InMemoryResponseCache:
    values: dict[str, str] = field(default_factory=dict)

    def get(self, key: str) -> str | None:
        return self.values.get(key)

    def set(self, key: str, value: str) -> None:
        self.values[key] = value
```

内存缓存适合学习和单进程测试，但进程重启后数据会消失。

## 二、换成 Redis 缓存

生产环境通常使用 Redis，因为多个 Worker 可以共享同一份缓存：

```python
class RedisResponseCache:
    def __init__(self, url: str):
        self.client = Redis.from_url(url, decode_responses=True)
        self.prefix = "langchain:lesson60:"

    def get(self, key: str) -> str | None:
        return self.client.get(self.prefix + key)

    def set(self, key: str, value: str) -> None:
        self.client.set(self.prefix + key, value, ex=600)
```

```ex=600``` 表示缓存 600 秒后过期。缓存一定要设置过期时间，否则旧回答可能长期存在。

本项目会优先连接本机 ServBay Redis；如果 Redis 暂时不可用，就回退到内存缓存。这个回退策略适合教学和本地开发，正式环境还应把 Redis 故障作为可观测事件记录下来。

## 三、Token 和费用预算

缓存只能减少调用，不能防止一次调用本身消耗过多 Token。可以用一个预算对象记录已用量：

```python
@dataclass
class Budget:
    max_tokens: int
    max_cost: float
    used_tokens: int = 0
    used_cost: float = 0.0

    def allow(self, tokens: int, cost: float) -> bool:
        return (
            self.used_tokens + tokens <= self.max_tokens
            and self.used_cost + cost <= self.max_cost
        )

    def consume(self, tokens: int, cost: float) -> None:
        self.used_tokens += tokens
        self.used_cost += cost
```

调用模型前先检查 ```allow```，通过后再记录 ```consume```。这样不会出现“调用结束才发现已经超预算”的问题。

## 四、缓存和预算如何配合

核心函数如下：

```python
def run_with_cache(question, cache, budget, model_call):
    cached = cache.get(question)
    if cached is not None:
        return cached, True

    answer, tokens, cost = model_call(question)

    if not budget.allow(tokens, cost):
        raise RuntimeError("超出模型预算")

    budget.consume(tokens, cost)
    cache.set(question, answer)
    return answer, False
```

执行顺序很重要：

1. 先查缓存；
2. 命中时直接返回，不消耗模型预算；
3. 未命中才调用模型；
4. 调用后检查预算；
5. 通过后记录用量并写入缓存。

本课的运行命令：

```bash
uv run python main.py --step 60 --question "什么是 RunnableParallel"
```

典型输出：

```text
缓存后端: ServBay Redis
第一次命中: False | 第二次命中: True
回答一致: True | 已用 Token: 100
```

第一次是 ```False```，表示没有命中缓存；第二次是 ```True```，表示直接复用了第一次的结果。

## 五、真实项目中的注意事项

缓存键不能只使用问题文本。至少要考虑：

- 模型名称和版本；
- 系统提示词版本；
- 温度等生成参数；
- 用户或租户标识；
- 知识库版本；
- 语言和输出格式。

例如，同一个问题在两个租户的私有知识库中可能有不同答案，不能共享缓存。

还要避免把密码、身份证号等敏感信息直接放入缓存。可以先脱敏，或者使用带权限边界的缓存键。

## 六、本步小结

本课最重要的设计是“先缓存、再预算、后调用”。缓存降低重复成本，预算保护系统上限，Redis 让多个 Worker 共享结果。

第 60 课代码位于 ```lessons/lesson_60_cost_cache.py```，可以修改 ```max_tokens```、```max_cost``` 和过期时间观察行为变化。

