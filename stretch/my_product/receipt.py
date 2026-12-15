"""ST1 · Adapter ảnh phiếu bọc từ Day 25 VisionAgent (src/lab25/parsing.py).

Đã sửa 2 lỗi ranh giới khi ghép vào Day 28:
1. Ép bbox từ float (Day 25 `_as_box`) sang 4 int (`_as_int_box`) đúng hợp đồng `evidence`.
2. Chuẩn hoá ngày giao (`dd/mm/yyyy`, `dd-mm-yyyy`, `yyyy-mm-dd`) sang ISO trong cả khối VLM JSON
   và OCR text; mọi chữ/trường thừa không tin cậy chỉ nằm trong `raw_text`.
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


def _as_int_box(v) -> list[int] | None:
    box = _as_box(v)
    return [int(round(x)) for x in box] if box is not None else None


def extract_fields(text: str) -> dict:
    return _first_dict(extract_json(text)) or {}


# ---- Adapter sang hợp đồng anh_phieu (Day 28) -------------------------------
_ID = re.compile(r"Mã đơn:\s*(DH-\d{3})\b")
_DATE = re.compile(r"Ngày giao:\s*(\S+)")
_DATE_FMTS = (
    (re.compile(r"^\d{2}/\d{2}/\d{4}$"), "%d/%m/%Y"),
    (re.compile(r"^\d{2}-\d{2}-\d{4}$"), "%d-%m-%Y"),
    (re.compile(r"^\d{4}-\d{2}-\d{2}$"), "%Y-%m-%d"),
)


def _parse_iso_date(raw) -> str | None:
    if not isinstance(raw, str):
        return None
    s = raw.strip()
    for pat, fmt in _DATE_FMTS:
        if pat.match(s):
            try:
                return datetime.strptime(s, fmt).date().isoformat()
            except ValueError:
                return None
    return None


def parse(blocks: list[dict]) -> dict:
    """Trả đúng 6 khoá hợp đồng anh_phieu (docs/CONTRACTS.md)."""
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
                    box = _as_int_box(fields[k])
                    break
            fallback_box = _as_int_box(b.get("bbox"))
            if isinstance(fields.get("order_id"), str) and re.match(r"^DH-\d{3}$", fields["order_id"]) and out["order_id"] is None:
                out["order_id"] = fields["order_id"]
                out["order_bbox"] = box if box is not None else fallback_box
            if fields.get("delivered_date") and out["delivered_date"] is None:
                iso = _parse_iso_date(fields["delivered_date"])
                if iso is not None:
                    out["delivered_date"] = iso
                    out["date_bbox"] = box if box is not None else fallback_box
            continue
        m = _ID.search(text)
        if m and out["order_id"] is None:
            out["order_id"], out["order_bbox"] = m.group(1), _as_int_box(b.get("bbox"))
        d = _DATE.search(text)
        if d and out["delivered_date"] is None:
            iso = _parse_iso_date(d.group(1))
            if iso is not None:
                out["delivered_date"], out["date_bbox"] = iso, _as_int_box(b.get("bbox"))
    out["ask_back"] = out["delivered_date"] is None
    return out
