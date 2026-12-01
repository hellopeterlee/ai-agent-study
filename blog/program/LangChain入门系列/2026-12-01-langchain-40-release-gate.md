---
slug: /langchain/lesson-40-release-gate
title: "LangChain入门: 40 建立 Agent 发布前质量门禁"
date: 2026-12-01
authors: peterlee
tags: [LangChain, LangGraph, AI, Agent, 测试, 发布, 生产实践]
keywords: [LangChain入门, Agent发布, 质量门禁, pytest, 回归评估, 生产检查清单]
description: "把测试、离线评估、安全检查和配置检查组合成发布门禁，判断 Agent 是否具备上线条件。"
---

到第 40 步，我们不再学习单个 API，而是把前面学到的能力组合成发布前检查。

一个 Agent 能运行，不代表它可以上线。

第 40 步建立四项质量门禁：

- 自动化测试必须通过；
- 离线评估达到阈值；
- 安全检查不能失败；
- 运行配置必须存在。

<!-- truncate -->

对应代码：[lesson_40_release_gate.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_40_release_gate.py)。

## 一、为什么要有发布门禁

没有门禁时，发布通常依赖：

```text
开发者手动运行一次
  ↓
感觉回答还不错
  ↓
直接上线
```

这种方式无法稳定发现旧功能回归、安全分支失效、Prompt 修改导致质量下降、配置缺失和关键测试没有执行。

门禁把“感觉可以上线”变成明确条件。

## 二、定义发布结果

```python
@dataclass(frozen=True)
class ReleaseGate:
    tests_passed: bool
    evaluation_average: float
    safety_passed: bool
    configuration_present: bool

    @property
    def ready(self) -> bool:
        return (
            self.tests_passed
            and self.evaluation_average >= 0.8
            and self.safety_passed
            and self.configuration_present
        )
```

只有所有条件都满足，ready 才是 True。

## 三、测试必须是硬门槛

第 33 步已经加入 pytest：

```bash
uv run pytest -q
```

发布脚本可以检查退出码：

```python
result = subprocess.run(
    [sys.executable, "-m", "pytest", "-q"],
    check=False,
)
tests_passed = result.returncode == 0
```

测试失败时应该停止发布，而不是继续部署。

## 四、评估不能只看平均分

第 34 步的平均分可以作为一个门槛：

```python
evaluation_average >= 0.8
```

但真实项目还应该检查安全问题、关键业务问题、最差样例、延迟和成本。

平均分高，不代表关键问题没有失败。

## 五、安全和配置检查

安全检查可以包括：

- 危险输入是否被拒绝；
- 工具参数是否经过白名单校验；
- 人工确认是否生效；
- Prompt Injection 测试是否通过；
- API Key 是否来自环境变量；
- .env 是否没有提交到仓库。

本课只检查配置文件存在，不会打印其中的秘密内容。

## 六、发布清单

```text
[ ] pytest 全部通过
[ ] 离线评估达到阈值
[ ] 安全回归通过
[ ] 配置和密钥来源正确
[ ] 超时、限流和预算已启用
[ ] LangSmith 或日志可观测
[ ] Checkpointer 可恢复
[ ] 部署后健康检查通过
[ ] 回滚方式已经准备
```

## 七、如何运行

```bash
uv run python main.py --step 40
```

成功时会看到：

```text
8 passed
测试通过: True
评估得分: 100%
安全检查: True
配置存在: True
发布结论: 可以发布
```

## 八、本阶段小结

从第 33 步到第 40 步，学习重点从“如何调用 LangChain”转向：

```text
如何测试
如何评估
如何暴露 API
如何限制资源
如何暂停恢复
如何保护生产接口
如何判断是否可以发布
```

这标志着项目从学习示例进入了一个可以继续演进的 Agent 工程骨架。

