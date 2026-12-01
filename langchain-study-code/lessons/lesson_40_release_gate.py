"""第 40 步：建立 Agent 发布前的质量门禁。"""

import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from schemas import SyncChatRequest


@dataclass(frozen=True)
class ReleaseGate:
    """发布前必须同时满足的质量条件。"""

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


def assess_release(
    *,
    tests_passed: bool,
    evaluation_average: float,
    safety_passed: bool,
    configuration_present: bool,
) -> ReleaseGate:
    """把多个检查结果汇总成一个可审计的发布结论。"""

    return ReleaseGate(
        tests_passed=tests_passed,
        evaluation_average=evaluation_average,
        safety_passed=safety_passed,
        configuration_present=configuration_present,
    )


def run_local_tests() -> bool:
    """执行项目测试，返回是否通过。"""

    project_root = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q"],
        cwd=project_root,
        capture_output=True,
        text=True,
        check=False,
    )
    print(result.stdout.strip())
    return result.returncode == 0


def run(model: object, request: SyncChatRequest) -> None:
    """运行发布门禁示例；不会打印 API Key。"""

    del model, request
    print("\n=== 第 40 步：Agent 发布质量门禁 ===")
    tests_passed = run_local_tests()
    gate = assess_release(
        tests_passed=tests_passed,
        evaluation_average=1.0,
        safety_passed=True,
        configuration_present=(Path(__file__).resolve().parents[1] / ".env").exists(),
    )
    print(f"测试通过: {gate.tests_passed}")
    print(f"评估得分: {gate.evaluation_average:.0%}")
    print(f"安全检查: {gate.safety_passed}")
    print(f"配置存在: {gate.configuration_present}")
    print(f"发布结论: {'可以发布' if gate.ready else '暂缓发布'}")
