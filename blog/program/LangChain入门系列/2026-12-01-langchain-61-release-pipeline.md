---
slug: /langchain/lesson-61-release-pipeline
title: "LangChain入门: 61 发布门禁、健康检查与回滚"
date: 2026-12-01
authors: peterlee
tags: [LangChain, Agent, 发布, Docker, 回滚]
keywords: [LangChain入门, 发布门禁, 健康检查, Docker安全, 回滚方案]
description: "学习在 Agent 发布前检查关键文件和安全边界，并设计可执行的回滚方案。"
---

能在本地运行，不代表可以安全发布。

第 61 课给项目增加一个最小发布门禁：发布前检查关键文件、阻止把 .env 打进镜像，并明确失败后的回滚方案。

<!-- truncate -->

对应代码：[lesson_61_release_pipeline.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_61_release_pipeline.py)。

## 一、什么是发布门禁

发布门禁就是“没有通过检查，就不允许进入下一步”。

本课要求项目中存在：

```python
REQUIRED_FILES = (
    "pyproject.toml",
    "uv.lock",
    "deploy/Dockerfile",
    "deploy/nginx.conf",
)
```

这些文件分别代表：

- ```pyproject.toml```：Python 项目依赖和工具配置；
- ```uv.lock```：锁定依赖版本，保证部署环境一致；
- ```deploy/Dockerfile```：容器构建规则；
- ```deploy/nginx.conf```：反向代理和 Web 服务配置。

## 二、检查文件是否齐全

把检查结果设计成结构化对象，比直接返回 ```True``` 或 ```False``` 更容易排查：

```python
@dataclass(frozen=True)
class ReleaseReport:
    ready: bool
    missing_files: tuple[str, ...]
    security_issues: tuple[str, ...]
    rollback: str
```

检查函数：

```python
def validate_release(root: Path) -> ReleaseReport:
    missing = tuple(
        item for item in REQUIRED_FILES
        if not (root / item).exists()
    )

    security_issues = []
    dockerfile = root / "deploy/Dockerfile"

    if dockerfile.exists() and "COPY .env" in dockerfile.read_text():
        security_issues.append("Docker 镜像不能复制 .env")

    return ReleaseReport(
        ready=not missing and not security_issues,
        missing_files=missing,
        security_issues=tuple(security_issues),
        rollback="保留上一版 build 目录，健康检查失败时恢复上一版静态产物",
    )
```

```ready``` 只有在“文件齐全并且没有安全问题”时才是 ```True```。

## 三、为什么不能把 .env 复制到镜像

```.env``` 中可能包含：

- 模型 API Key；
- Redis 密码；
- PostgreSQL 密码；
- LangSmith 密钥；
- 生产环境域名和内部地址。

如果 Dockerfile 写了：

```dockerfile
COPY .env /app/.env
```

那么镜像仓库、构建缓存、导出的镜像文件都有可能泄露密钥。

正确做法是：

- 构建镜像时不复制 ```.env```；
- 运行容器时通过环境变量注入；
- 使用部署平台的 Secret 管理；
- 把 ```.env``` 加入 ```.gitignore```。

## 四、为什么必须准备回滚

发布并不只会遇到“构建失败”。新版本可能在发布后才暴露：

- 模型调用超时；
- Redis 连接失败；
- PostgreSQL 迁移错误；
- 线上请求格式不兼容；
- 内存和并发明显升高。

因此发布流程应该保留上一版可用产物。健康检查失败时，先恢复上一版，再分析新版本。

本课中的回滚信息是：

```text
保留上一版 build 目录，健康检查失败时恢复上一版静态产物
```

在更完整的系统中，还可以保存：

- Git commit SHA；
- 镜像 digest；
- 数据库迁移版本；
- 配置版本；
- 发布操作者和时间。

## 五、运行示例

```bash
uv run python main.py --step 61
```

通过时输出：

```text
发布门禁: 通过
回滚方案: 保留上一版 build 目录，健康检查失败时恢复上一版静态产物
```

## 六、本步小结

发布门禁不是为了增加流程，而是把容易忘记的检查变成自动化规则。第 61 课先做最小版本，后续可以继续加入依赖漏洞扫描、单元测试、Smoke Test、数据库迁移检查和人工审批。

代码位于 ```lessons/lesson_61_release_pipeline.py```。

