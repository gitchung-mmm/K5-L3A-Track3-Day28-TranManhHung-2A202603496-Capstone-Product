"""ST1 · Adapter trí nhớ bọc từ Day 18 MemorySystems4Agent (memory_store.py, vi_text.py).

Đã sửa 2 lỗi ranh giới khi ghép vào Day 28:
1. Bắt `ValueError` từ `validate_user_id` khi gặp `customer_id` chứa path traversal (`../KH-501`)
   và trả lịch sử rỗng an toàn thay vì crash hoặc rò dữ liệu khách khác.
2. Chỉ tính sự kiện bồi thường từ sổ cái hệ thống (`by == "system"` và chưa vô hiệu).
"""
from __future__ import annotations

import re
import unicodedata

# ---- Trích từ Day 18 MemorySystems4Agent: vi_text.py & memory_store.py ------
_UNSAFE_USER_RE = re.compile(r"[/\\:\x00]")


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", text or "")).strip()


def validate_user_id(user_id: str) -> str:
    raw = normalize_text(user_id)
    if not raw or raw in {".", ".."} or ".." in raw or _UNSAFE_USER_RE.search(raw):
        raise ValueError(f"Unsafe user_id: {user_id!r}")
    return raw


# ---- Adapter sang hợp đồng tri_nho (Day 28) ---------------------------------
def history(memory: dict, customer_id: str, order_id: str | None) -> dict:
    """Trả đúng hợp đồng tri_nho (docs/CONTRACTS.md), giữ tường cách ly người dùng của Day 18."""
    try:
        uid = validate_user_id(customer_id)
    except ValueError:
        return {"prior_comp": 0, "events": [], "notes": []}
    events = memory.get(uid, [])
    comps = [
        e for e in events
        if e.get("type") == "compensation"
        and e.get("order_id") == order_id
        and not e.get("invalidated")
        and e.get("by") == "system"
    ]
    notes = [
        {"text": normalize_text(e["text"]), "by": e["by"], "at": e["at"]}
        for e in events
        if e.get("type") == "note"
    ]
    return {
        "prior_comp": sum(e["amount"] for e in comps),
        "events": [{k: e[k] for k in ("order_id", "amount", "at", "by")} for e in comps],
        "notes": notes,
    }
