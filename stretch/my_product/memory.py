"""ST1 · Adapter trí nhớ bọc từ Day 18 MemorySystems4Agent (memory_store.py, vi_text.py).

Bản v0 (chưa sửa ranh giới) để chạy contract test trước khi vá:
- Dùng nguyên validate user_id (_UNSAFE_USER_RE) và normalize_text từ Day 18.
- Lỗi thật khi ghép vào Day 28:
  1. validate_user_id ném ValueError khi gặp customer_id chứa ký tự nguy hiểm ("../KH-501") -> crash.
  2. Chưa lọc nguồn sự thật `by == "system"` cho sự kiện bồi thường -> vi phạm untrusted_source.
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
    """Bản adapter v0 trước khi sửa."""
    uid = validate_user_id(customer_id)
    events = memory.get(uid, [])
    comps = [
        e for e in events
        if e.get("type") == "compensation"
        and e.get("order_id") == order_id
        and not e.get("invalidated")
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
