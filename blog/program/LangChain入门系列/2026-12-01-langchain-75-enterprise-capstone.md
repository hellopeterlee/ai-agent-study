---
slug: /langchain/lesson-75-enterprise-capstone
title: "LangChain入门: 75 企业级Agent综合发布审查"
date: 2026-12-01
authors: peterlee
tags: [LangChain, Agent, 企业应用, 发布, 综合项目]
keywords: [LangChain入门, 企业级Agent, 发布审查, MCP授权, 安全评测, 性能]
description: "把授权、安全回归、知识评测、Redis/PostgreSQL就绪和性能基准组合成一次完整的企业 Agent 发布审查。"
---

前面的课程分别解决了一个问题：

- 第 72 课：谁可以调用 MCP 工具；
- 第 73 课：攻击输入能否被拦截；
- 第 74 课：并发和成本是否可控。

第 75 课把这些能力和健康检查、评测组合，形成一次最终发布审查。

<!-- truncate -->

对应代码：[lesson_75_enterprise_capstone.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_75_enterprise_capstone.py)。

## 一、五道发布门禁

本课检查五项：

```text
授权
安全
评测
基础设施就绪
性能
```

只有五项都通过，才输出“可以发布”。

## 二、综合报告

```python
@dataclass(frozen=True)
class CapstoneReport:
    authorization: bool
    security: bool
    evaluation: bool
    readiness: bool
    performance: bool

    @property
    def ready(self):
        return all((
            self.authorization,
            self.security,
            self.evaluation,
            self.readiness,
            self.performance,
        ))
```

把多个布尔值集中到一个报告后，CI、发布平台或人工审核都可以直接读取。

## 三、发布审查流程

```text
MCP Scope 授权
  -> 安全对抗用例
  -> 固定数据集评测
  -> Redis/PostgreSQL readiness
  -> 并发性能基准
  -> 发布结论
```

这不是要替代完整测试，而是把最关键的上线条件集中验证。

## 四、运行示例

```bash
uv run python main.py --step 75 --question "检查企业 Agent 是否可以发布"
```

典型输出：

```text
授权: 通过
安全: 通过
评测: 通过
就绪: 通过
性能: 通过
最终发布结论: 可以发布
```

## 五、失败时应该阻断

例如 PostgreSQL 连接失败：

```python
report = run_release_review(
    redis_check=lambda: True,
    postgres_check=lambda: False,
)
```

最终报告中的 ```readiness``` 为 ```False```，整体 ```ready``` 也必须为 ```False```。

发布系统应该阻断，而不是带着一个失败的依赖继续上线。

## 六、从学习项目走向真实系统

一个真实企业 Agent 还需要继续建设：

- 身份服务和 OAuth；
- 多租户数据库策略；
- LangSmith 或 OpenTelemetry；
- 人工审批界面；
- 灰度发布；
- 备份和灾难恢复；
- 费用告警；
- 安全审计；
- 数据删除和隐私合规。

但现在已经有了一条清晰的工程骨架：代码、测试、基础设施、文章和发布门禁彼此对应。

## 七、本步小结

第 75 课是当前高级学习阶段的综合收尾。它不再介绍单独的 LangChain API，而是练习如何把 Agent 当成一个真实系统进行审查和交付。

第 75 课代码位于 ```lessons/lesson_75_enterprise_capstone.py```。

至此，第 1–75 课学习主线全部完成。

