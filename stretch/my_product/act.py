"""ST1 · Adapter hành động bọc từ Day 24 MCP-A2A-AI-Gateway (src/student_agent/resilience.py).

Bản v0 (chưa sửa ranh giới) để chạy contract test trước khi vá:
- Dùng nguyên hàm idempotency_key (canonical JSON + SHA-256 `idem_...`) và ErrorKind từ Day 24.
- Lỗi thật khi ghép vào Day 28: truyền `attempt` vào arguments của `idempotency_key(...)`
  làm mỗi lần retry sinh khoá SHA-256 khác nhau -> idempotency_unstable & duplicate_write.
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
    """Bản adapter v0 trước khi sửa: gắn `attempt` vào payload khoá chống trùng."""
    sent: list[dict] = []
    outcome = decision["outcome"]
    if outcome == "ASK_BACK":
        server.request_info(case_id, decision.get("ask_field", "order_id"))
        return sent
    if outcome == "DENY":
        server.close_case(case_id, decision.get("reason", ""))
        return sent
    for attempt in range(MAX_ATTEMPTS):
        key = idempotency_key(
            case_id,
            "create_ticket",
            {"order_id": decision["order_id"], "amount": decision["amount"], "status": outcome, "attempt": attempt},
        )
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
