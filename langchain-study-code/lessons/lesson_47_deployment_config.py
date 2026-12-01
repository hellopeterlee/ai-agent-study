"""第 47 步：准备 Docker、Nginx 和 HTTPS 部署配置。"""

from pathlib import Path
from typing import Any

from schemas import SyncChatRequest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEPLOY_DIR = PROJECT_ROOT / "deploy"


def validate_deployment_files() -> dict[str, bool]:
    """检查部署模板是否包含关键文件和关键配置。"""

    dockerfile = DEPLOY_DIR / "Dockerfile"
    nginx = DEPLOY_DIR / "nginx.conf"
    return {
        "Dockerfile": dockerfile.exists() and "uvicorn" in dockerfile.read_text(),
        "nginx.conf": nginx.exists() and "proxy_buffering off" in nginx.read_text(),
        "https_boundary": nginx.exists() and "X-Forwarded-Proto" in nginx.read_text(),
    }


def run(model: Any, request: SyncChatRequest) -> None:
    """检查部署配置，不执行 Docker 构建和远程发布。"""

    del model, request
    print("\n=== 第 47 步：Docker、Nginx 与 HTTPS 部署 ===")
    checks = validate_deployment_files()
    for name, passed in checks.items():
        print(f"{name}: {'通过' if passed else '缺失'}")
    print("部署原则：容器运行应用，Nginx 负责域名/HTTPS/反向代理")
