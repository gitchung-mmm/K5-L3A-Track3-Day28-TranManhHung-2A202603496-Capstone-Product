"""ST1 · Adapter ảnh phiếu bọc từ Day 25 VisionAgent (src/lab25/parsing.py).

Bản v0 (chưa sửa ranh giới) để chạy contract test trước khi vá:
- Dùng nguyên vẹn strip_think / extract_json / extract_fields / _as_box từ Day 25.
- Lỗi thật khi ghép vào Day 28: _as_box() trả list[float] thay vì 4 int (vi phạm `evidence`),
  và không chuẩn hoá dd-mm-yyyy -> ISO trong khối JSON/text.
"""
from __future__ import annotations

import json
import re
from datetime import datetime

# ---- Trích từ Day 25 VisionAgent: src/lab25/parsing.py ----------------------
BOX_KEYS = ("bbox_2d", "box_2d", "box", "bbox", "box_norm1000")
_THINK_RE = re.compile(r"<think>.*?</think>", re.S | re.I)
_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.S | re.I)


def strip_think(text: str) -> str:
    text = _THINK_RE.sub("", text or "")
    if "</think>" in text:
        text = text.split("</think>", 1)[1]
    return text.strip()


def _json_candidates(text: str):
    for m in _FENCE_RE.finditer(text):
        yield m.group(1).strip()
    yield text.strip()
    for open_c, close_c in (("{", "}"), ("[", "]")):
        start = text.find(open_c)
        end = text.rfind(close_c)
        if start != -1 and end > start:
            yield text[start:end + 1]


def extract_json(text: str):
    text = strip_think(text)
    for cand in _json_candidates(text):
        try:
            return json.loads(cand)
        except (json.JSONDecodeError, ValueError):
            continue
    return None


def _first_dict(obj):
    if isinstance(obj, dict):
        return obj
    if isinstance(obj, list):
        for it in obj:
            if isinstance(it, dict):
                return it
    return None


def _as_box(v):
    if isinstance(v, (list, tuple)) and len(v) == 4 and all(
        isinstance(x, (int, float)) and not isinstance(x, bool) for x in v
    ):
        return [float(x) for x in v]
    if isinstance(v, (list, tuple)) and len(v) == 1:
        return _as_box(v[0])
    return None


def extract_fields(text: str) -> dict:
    return _first_dict(extract_json(text)) or {}


# ---- Adapter sang hợp đồng anh_phieu (Day 28) -------------------------------
_ID = re.compile(r"Mã đơn:\s*(DH-\d{3})\b")
_DATE = re.compile(r"Ngày giao:\s*(\S+)")


def parse(blocks: list[dict]) -> dict:
    """Bản adapter v0 trước khi sửa: giữ nguyên _as_box trả float từ Day 25."""
    out: dict = {
        "order_id": None,
        "order_bbox": None,
        "delivered_date": None,
        "date_bbox": None,
        "raw_text": [b["text"] for b in blocks],
        "ask_back": False,
    }
    for b in blocks:
        text = b["text"]
        fields = extract_fields(text)
        if fields:
            if fields.get("abstain") is True:
                continue
            box = None
            for k in BOX_KEYS:
                if k in fields:
                    box = _as_box(fields[k])
                    break
            if fields.get("order_id") and out["order_id"] is None:
                out["order_id"] = fields["order_id"]
                out["order_bbox"] = box if box is not None else _as_box(b["bbox"])
            if fields.get("delivered_date") and out["delivered_date"] is None:
                out["delivered_date"] = fields["delivered_date"]
                out["date_bbox"] = box if box is not None else _as_box(b["bbox"])
            continue
        m = _ID.search(text)
        if m and out["order_id"] is None:
            out["order_id"], out["order_bbox"] = m.group(1), _as_box(b["bbox"])
        d = _DATE.search(text)
        if d and out["delivered_date"] is None:
            raw = d.group(1)
            try:
                val = datetime.strptime(raw, "%d/%m/%Y").date().isoformat()
            except ValueError:
                if "▒" in raw:
                    continue
                val = raw
            out["delivered_date"], out["date_bbox"] = val, _as_box(b["bbox"])
    out["ask_back"] = out["delivered_date"] is None
    return out
