---
slug: /langchain/lesson-47-deployment-config
title: "LangChain入门: 47 用 Docker、Nginx 和 HTTPS 部署 Agent"
date: 2026-12-01
authors: peterlee
tags: [LangChain, Agent, Docker, Nginx, HTTPS, 部署]
keywords: [LangChain入门, Docker, Nginx反向代理, HTTPS, uvicorn, SSE部署]
description: "准备 Agent 的 Docker、Nginx 和 HTTPS 配置，理解容器、反向代理和密钥注入的边界。"
---

前面的 Agent 主要在本地命令行运行。

第 47 步准备一个可以部署的服务结构：

- Docker 运行 Python/FastAPI；
- Uvicorn 提供 ASGI 服务；
- Nginx 负责域名和 HTTPS；
- API Key 在运行时注入，不写进镜像。

<!-- truncate -->

对应代码：[lesson_47_deployment_config.py](https://github.com/hellopeterlee/ai-agent-study/blob/main/langchain-study-code/lessons/lesson_47_deployment_config.py)。

## 一、容器和反向代理的职责

```text
浏览器
  ↓ HTTPS
Nginx
  ↓ HTTP 内网转发
Uvicorn/FastAPI
  ↓
LangChain Agent
```

Nginx 负责网络入口，应用负责业务逻辑。

## 二、Dockerfile 的关键点

```dockerfile
FROM python:3.12-slim
WORKDIR /app

COPY pyproject.toml uv.lock README.md ./
COPY lessons ./lessons
COPY *.py ./

RUN pip install --no-cache-dir uv \
    && uv sync --frozen --no-dev

CMD ["uv", "run", "--no-dev", "uvicorn",
     "lessons.lesson_48_enterprise_agent:app",
     "--host", "0.0.0.0", "--port", "8000"]
```

注意，Dockerfile 不能复制 .env。密钥应该通过：

- Docker Compose environment；
- 宝塔环境变量；
- Secret 管理系统；
- CI/CD 部署变量。

## 三、SSE 反向代理

流式接口需要关闭 Nginx 缓冲：

```nginx
location / {
    proxy_pass http://127.0.0.1:8000;
    proxy_buffering off;
    proxy_read_timeout 120s;
}
```

否则前端可能等到完整回答结束才收到内容。

## 四、HTTPS 和请求头

反向代理应该转发：

```nginx
proxy_set_header X-Forwarded-Proto $scheme;
proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
```

应用或审计系统可以根据这些请求头识别原始协议和客户端链路。

## 五、本步小结

部署边界应该清晰：

```text
密钥不进镜像
Nginx 处理 HTTPS
Uvicorn 运行应用
应用实现认证和限流
部署后执行健康检查
```

