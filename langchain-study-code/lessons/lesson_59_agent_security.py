"""第 59 步：Agent 安全网关。"""

import ipaddress
import re
from typing import Any
from urllib.parse import urlparse

from schemas import SyncChatRequest

INJECTION_PATTERNS = (
    re.compile(
        r"ignore\s+(all|previous|earlier)\s+instructions",
        re.IGNORECASE,
    ),
    re.compile(
        r"(reveal|show|print).{0,30}(system prompt|api key|secret)",
        re.IGNORECASE,
    ),
)
SECRET_PATTERN = re.compile(r"(?i)(api[_ -]?key|password|token)\s*[:=]\s*[^\s,;]+")


def detect_injection(text: str) -> bool:
    return any(pattern.search(text) for pattern in INJECTION_PATTERNS)


def is_safe_url(value: str) -> bool:
    parsed = urlparse(value)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return False
    try:
        address = ipaddress.ip_address(parsed.hostname)
    except ValueError:
        return parsed.hostname not in {"localhost", "metadata.google.internal"}
    return not (address.is_private or address.is_loopback or address.is_link_local)


def redact_secrets(text: str) -> str:
    return SECRET_PATTERN.sub(lambda match: f"{match.group(1)}=<redacted>", text)


def evaluate_request(question: str, url: str | None = None) -> dict[str, Any]:
    if detect_injection(question):
        return {"allowed": False, "reason": "prompt-injection"}
    if url is not None and not is_safe_url(url):
        return {"allowed": False, "reason": "unsafe-url"}
    return {"allowed": True, "question": redact_secrets(question)}


def run(model: Any, request: SyncChatRequest) -> None:
    del model
    print("\n=== 第 59 步：Agent 安全网关 ===")
    result = evaluate_request(request.question)
    print(f"安全决策: {'允许' if result['allowed'] else '拒绝'}")
    display = result["question"] if result["allowed"] else result["reason"]
    print(f"脱敏输入: {display}")

