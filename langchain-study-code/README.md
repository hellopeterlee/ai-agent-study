# LangChain 学习代码

这里保存《LangChain 入门系列》对应的 Python 学习代码。

## 运行方式

请在本目录创建 `.env`，配置模型、Redis 和 PostgreSQL。真实密钥不要提交到 GitHub。

```bash
uv sync
uv run pytest -q tests
uv run python main.py --step 1
```

每篇博客文章底部都有对应的 `lessons/lesson_xx_*.py` 文件链接。

## 目录说明

- `lessons/`：第 1–75 课的示例代码
- `tests/`：课程测试
- `main.py`：统一命令行入口
- `settings.py`：环境变量配置

本目录不包含 `.env`、本地数据库、向量库和缓存文件。
