---
slug: /langchain/lesson-72-mcp-authorization
title: "LangChain入门: 72 MCP工具授权与Scope"
date: 2026-12-01
authors: peterlee
tags: [LangChain, MCP, OAuth, 授权, 安全]
keywords: [LangChain入门, MCP授权, OAuth, Scope, Bearer Token, 工具权限]
description: "学习给 MCP 工具增加 Token、Scope 和过期时间检查，让不同工具拥有不同的访问权限。"
---

第 58 课已经学习了 MCP 工具白名单，但“工具在白名单中”不等于“当前用户有权使用它”。

第 72 课继续增加用户身份和 Scope 权限。

<!-- truncate -->

对应代码：[lesson_72_mcp_authorization.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_72_mcp_authorization.py)。

## 一、白名单和授权的区别

白名单回答：

> 系统是否允许这个工具存在？

授权回答：

> 当前用户是否允许调用这个工具？

例如：

- ```search_public_docs```：所有登录用户都可以使用；
- ```search_private_docs```：需要 ```docs:read```；
- ```delete_document```：需要 ```docs:delete```。

## 二、定义访问令牌

```python
@dataclass(frozen=True)
class AccessToken:
    subject: str
    scopes: frozenset[str]
    expires_at: int
```

Token 中至少要能得到：

- 用户是谁；
- 用户拥有哪些 Scope；
- Token 什么时候过期。

真实 OAuth 流程中，服务端还要验证签名、issuer、audience 和 JWKS。第 72 课先聚焦工具授权判断。

## 三、按工具检查 Scope

```python
class MCPAuthorizer:
    def __init__(self, protected_tools):
        self.protected_tools = protected_tools

    def authorize(self, tool_name, token):
        required_scope = self.protected_tools.get(tool_name)

        if required_scope is None:
            return AuthorizationDecision(True, "public-tool")

        if token is None:
            return AuthorizationDecision(False, "missing-token")

        if required_scope not in token.scopes:
            return AuthorizationDecision(
                False,
                "insufficient-scope",
                token.subject,
            )

        return AuthorizationDecision(
            True,
            "authorized",
            token.subject,
        )
```

权限应该在 MCP HTTP 边界和工具调用边界都进行校验，不能只依赖模型自己遵守提示词。

## 四、Token 过期

即使 Scope 正确，过期 Token 也不能使用：

```python
now = int(datetime.now(UTC).timestamp())
if token.expires_at <= now:
    return AuthorizationDecision(
        False,
        "expired-token",
        token.subject,
    )
```

生产环境还应该处理：

- Token 撤销；
- 用户禁用；
- 权限变更；
- audience 不匹配；
- 重放攻击；
- 最小 Scope。

## 五、运行示例

```bash
uv run python main.py --step 72 --question "读取私有知识库"
```

典型输出：

```text
工具: search_private_docs | 允许: True
原因: authorized | subject: demo-user
```

你可以把 Token 的 Scope 改成 ```profile:read```，观察 ```insufficient-scope``` 结果。

## 六、本步小结

MCP 工具安全至少包含工具白名单、身份认证、Scope 授权和服务端校验。模型可以请求工具，但最后是否允许执行，必须由可信的服务端决定。

第 72 课代码位于 ```lessons/lesson_72_mcp_authorization.py```。

