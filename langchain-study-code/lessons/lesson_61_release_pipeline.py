"""第 61 步：发布清单、健康检查和回滚信息。"""

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from schemas import SyncChatRequest

REQUIRED_FILES = (
    "pyproject.toml",
    "uv.lock",
    "deploy/Dockerfile",
    "deploy/nginx.conf",
)


@dataclass(frozen=True)
class ReleaseReport:
    ready: bool
    missing_files: tuple[str, ...]
    security_issues: tuple[str, ...]
    rollback: str


def validate_release(root: Path) -> ReleaseReport:
    missing = tuple(item for item in REQUIRED_FILES if not (root / item).exists())
    security_issues: list[str] = []
    dockerfile = root / "deploy/Dockerfile"
    if dockerfile.exists() and "COPY .env" in dockerfile.read_text(encoding="utf-8"):
        security_issues.append("Docker 镜像不能复制 .env")
    return ReleaseReport(
        ready=not missing and not security_issues,
        missing_files=missing,
        security_issues=tuple(security_issues),
        rollback="保留上一版 build 目录，健康检查失败时恢复上一版静态产物",
    )


def run(model: Any, request: SyncChatRequest) -> None:
    del model, request
    root = Path(__file__).resolve().parents[1]
    report = validate_release(root)
    print("\n=== 第 61 步：发布清单与回滚 ===")
    print(f"发布门禁: {'通过' if report.ready else '阻断'}")
    print(f"回滚方案: {report.rollback}")

