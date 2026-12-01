from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import quote

from pydantic import BaseModel, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseModel):
    database_host: str
    database_port: int


class ModelSettings(BaseModel):
    model_name: str
    model_url: str
    model_key: SecretStr
    thinking: Literal["enabled", "disabled"] = "disabled"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(Path(__file__).parent / ".env"), env_file_encoding="utf-8"
    )

    database_host: str = "127.0.0.1"
    database_port: int = 3306

    deepseek_api_key: SecretStr
    deepseek_base_url: str
    deepseek_model: str
    deepseek_thinking: Literal["enabled", "disabled"] = "disabled"

    qianfan_api_key: SecretStr | None = None
    qianfan_base_url: str = "https://qianfan.baidubce.com/v2"
    qianfan_embedding_model: str = "embedding-v1"

    # ServBay 本机基础设施。密码只从 .env 或环境变量读取，不写入业务代码。
    redis_url: str = "redis://127.0.0.1:6379/0"
    postgres_host: str = "127.0.0.1"
    postgres_port: int = 5432
    postgres_user: str = "postgres"
    postgres_password: SecretStr | None = None
    postgres_db: str = "postgres"

    @property
    def database_setting(self) -> DatabaseSettings:
        return DatabaseSettings(
            database_host=self.database_host,
            database_port=self.database_port,
        )

    @property
    def model_setting(self) -> ModelSettings:
        return ModelSettings(
            model_name=self.deepseek_model,
            model_url=self.deepseek_base_url,
            model_key=self.deepseek_api_key,
            thinking=self.deepseek_thinking,
        )

    @property
    def postgres_dsn(self) -> str:
        """生成 PostgreSQL DSN；密码不会出现在日志或业务代码中。"""

        password = quote(
            self.postgres_password.get_secret_value()
            if self.postgres_password is not None
            else "",
            safe="",
        )
        user = quote(self.postgres_user, safe="")
        database = quote(self.postgres_db, safe="")
        return (
            f"postgresql://{user}:{password}@{self.postgres_host}:"
            f"{self.postgres_port}/{database}"
        )


@lru_cache
def get_settings() -> Settings:
    # DeepSeek 配置来自 .env 或环境变量，类型检查器无法感知这一点，
    # 因此这里忽略它关于“缺少参数”的提示。
    return Settings()  # pyright: ignore[reportCallIssue]
