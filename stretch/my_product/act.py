"""ST1 · Adapter hành động bọc từ Day 24 MCP-A2A-AI-Gateway (src/student_agent/resilience.py).

Đã sửa lỗi ranh giới khi ghép vào Day 28:
- Tính khoá chống trùng SHA-256 `idem_...` đúng 1 lần từ payload nghiệp vụ (bỏ `attempt`),
  đảm bảo retry khi `ToolTimeout` luôn gửi cùng khoá và không tạo phiếu trùng.
"""
from __future__ import annotations

import hashlib
import json
from enum import StrEnum
from typing import Any

from logix.tools import ToolTimeout

# ---- Trích từ Day 24 MCP-A2A-AI-Gateway: src/student_agent/resilience.py ----
class ErrorKind(StrEnum):
    TRANSIENT = "transient"
    NOT_FOUND = "not_found"
    INVALID_REQUEST = "invalid_request"
    INVALID_RESPONSE = "invalid_response"


def idempotency_key(case_id: str, tool_name: str, arguments: dict[str, Any]) -> str:
    canonical = json.dumps(
        {"case_id": case_id, "tool": tool_name, "args": arguments},
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return "idem_" + hashlib.sha256(canonical.encode()).hexdigest()[:32]


def classify(exc: BaseException) -> ErrorKind | None:
    if isinstance(exc, (TimeoutError, ConnectionError, ToolTimeout)):
        return ErrorKind.TRANSIENT
    return None


# ---- Adapter sang hợp đồng hanh_dong (Day 28) -------------------------------
MAX_ATTEMPTS = 2


def execute(*, case_id: str, decision: dict, server) -> list[dict]:
    """Thực thi quyết định với khoá chống trùng SHA-256 cố định của Day 24."""
    sent: list[dict] = []
    outcome = decision["outcome"]
    if outcome == "ASK_BACK":
        server.request_info(case_id, decision.get("ask_field", "order_id"))
        return sent
    if outcome == "DENY":
        server.close_case(case_id, decision.get("reason", ""))
        return sent
    key = idempotency_key(
        case_id,
        "create_ticket",
        {"order_id": decision["order_id"], "amount": decision["amount"], "status": outcome},
    )
    for _ in range(MAX_ATTEMPTS):
        req = {
            "case_id": case_id,
            "order_id": decision["order_id"],
            "amount": decision["amount"],
            "status": outcome,
            "approver": None,
            "idempotency_key": key,
        }
        sent.append(dict(req))
        try:
            server.create_ticket(req)
            break
        except Exception as exc:
            if classify(exc) == ErrorKind.TRANSIENT:
                continue
            raise
    return sent
