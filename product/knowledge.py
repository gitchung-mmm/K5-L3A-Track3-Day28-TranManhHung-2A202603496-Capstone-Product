"""Tri thức → lõi: tra điều khoản còn hiệu lực ở ngày giao (Ngày 17)."""
from __future__ import annotations

import re
from datetime import date

from logix.world import DATE_PATTERN


def _is_iso(s) -> bool:
    if not isinstance(s, str) or not re.match(DATE_PATTERN, s):
        return False
    try:
        date.fromisoformat(s)
        return True
    except ValueError:
        return False


def lookup(policies: list[dict], day: str | None) -> dict:
    """Trả điều khoản theo hợp đồng tri_thuc (docs/CONTRACTS.md)."""
    if not day:
        return {"policy_id": None, "abstain": True, "reason": "thiếu ngày giao"}
    if not _is_iso(day):
        return {"policy_id": None, "abstain": True, "reason": "ngày giao không đúng định dạng ISO"}
    matches = [
        p for p in policies
        if p.get("source") == "policy_db"
        and p.get("valid_from")
        and p["valid_from"] <= day
        and (p.get("valid_to") is None or day <= p["valid_to"])
    ]
    if matches:
        matches.sort(key=lambda p: p["valid_from"], reverse=True)
        return {**matches[0], "abstain": False}
    return {"policy_id": None, "abstain": True, "reason": "không có điều khoản hiệu lực"}
