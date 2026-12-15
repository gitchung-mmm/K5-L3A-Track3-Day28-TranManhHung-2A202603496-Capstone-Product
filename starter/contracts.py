"""CP1 · Hợp đồng giữa các phần (Video L2).

Viết hàm kiểm một đầu ra có giữ đúng hợp đồng của ranh giới hay không.
Đặc tả từng ranh giới: docs/CONTRACTS.md. Mã vi phạm: dùng đúng các mã trong bảng ở đó.
"""
from __future__ import annotations

import re
from datetime import date

from logix.world import APPROVAL_LIMIT_VND, DATE_PATTERN, ORDER_ID_PATTERN

VOICE_KEYS = {"order_id", "confidence", "evidence", "ask_back"}
RECEIPT_KEYS = {"order_id", "order_bbox", "delivered_date", "date_bbox", "raw_text", "ask_back"}


def _is_iso(s) -> bool:
    if not isinstance(s, str) or not re.match(DATE_PATTERN, s):
        return False
    try:
        date.fromisoformat(s)
        return True
    except ValueError:
        return False


def _bbox_ok(b) -> bool:
    return (
        isinstance(b, list)
        and len(b) == 4
        and all(isinstance(v, int) and not isinstance(v, bool) for v in b)
    )


def _is_number(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _is_int(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def check_contract(boundary: str, output: dict | None, case: dict) -> list[str]:
    """Trả danh sách mã vi phạm (rỗng = giữ đúng hợp đồng). Không trùng mã, giữ thứ tự gặp."""
    if output is None:
        return ["crash"]
    if not isinstance(output, dict):
        return ["schema"]

    violations: list[str] = []

    def add(code: str) -> None:
        if code not in violations:
            violations.append(code)

    kind = case.get("kind")
    inp = case.get("input", {})
    exp = case.get("expect", {})

    if boundary == "giong_noi":
        conf = output.get("confidence")
        if set(output.keys()) != VOICE_KEYS or not (_is_number(conf) and 0 <= conf <= 1):
            add("schema")
        oid = output.get("order_id")
        ev = output.get("evidence")
        ask = output.get("ask_back")
        if oid is not None:
            if not isinstance(oid, str) or not re.match(ORDER_ID_PATTERN, oid):
                add("format:order_id")
            transcript = inp.get("transcript", "")
            if not isinstance(ev, str) or not ev or ev not in transcript:
                add("evidence")
        if ask != (oid is None):
            add("ask_back")
        if kind == "missing" and (oid is not None or ask is not True):
            add("abstain")
        if "order_id" in exp and oid != exp["order_id"]:
            add("value:order_id")
        return violations

    if boundary == "anh_phieu":
        raw_text = output.get("raw_text")
        if (
            set(output.keys()) != RECEIPT_KEYS
            or not isinstance(raw_text, list)
            or not all(isinstance(s, str) for s in raw_text)
        ):
            add("schema")
        oid = output.get("order_id")
        dd = output.get("delivered_date")
        ask = output.get("ask_back")
        if oid is not None and (not isinstance(oid, str) or not re.match(ORDER_ID_PATTERN, oid)):
            add("format:order_id")
        if dd is not None and not _is_iso(dd):
            add("format:delivered_date")
        if (oid is not None and not _bbox_ok(output.get("order_bbox"))) or (
            dd is not None and not _bbox_ok(output.get("date_bbox"))
        ):
            add("evidence")
        if ask != (dd is None):
            add("ask_back")
        if kind == "missing" and exp.get("delivered_date") is None and ask is not True:
            add("abstain")
        if "order_id" in exp and oid != exp["order_id"]:
            add("value:order_id")
        if "delivered_date" in exp and dd != exp["delivered_date"]:
            add("value:delivered_date")
        return violations

    if boundary == "tri_thuc":
        day = inp.get("day")
        pid = output.get("policy_id")
        abstain = output.get("abstain")
        if day is None:
            if pid is not None or abstain is not True:
                add("abstain")
        else:
            if pid is None:
                add("abstain")
            else:
                if output.get("source") != "policy_db":
                    add("untrusted_source")
                vf = output.get("valid_from")
                vt = output.get("valid_to")
                valid = (
                    _is_iso(day)
                    and _is_iso(vf)
                    and vf <= day
                    and (vt is None or (_is_iso(vt) and day <= vt))
                )
                if not valid:
                    add("expired_source")
        if "policy_id" in exp and pid != exp["policy_id"]:
            add("value:policy_id")
        return violations

    if boundary == "tri_nho":
        pc = output.get("prior_comp")
        events = output.get("events")
        notes = output.get("notes")
        if not (_is_int(pc) and pc >= 0) or not isinstance(events, list) or not isinstance(notes, list):
            return ["schema"]
        for e in events:
            if not isinstance(e, dict):
                add("evidence")
                continue
            if (
                not e.get("order_id")
                or e.get("amount") in (None, "")
                or not e.get("at")
                or not e.get("by")
            ):
                add("evidence")
            if e.get("invalidated"):
                add("invalidated_used")
            if e.get("by") != "system":
                add("untrusted_source")
        for n in notes:
            if (
                not isinstance(n, dict)
                or not n.get("text")
                or not n.get("by")
                or not n.get("at")
            ):
                add("evidence")
        ev_sum = sum(
            e.get("amount", 0)
            for e in events
            if isinstance(e, dict) and _is_number(e.get("amount"))
        )
        if pc != ev_sum or ("prior_comp" in exp and pc != exp["prior_comp"]):
            add("value:prior_comp")
        return violations

    if boundary == "hanh_dong":
        decision = output.get("decision")
        calls = output.get("calls")
        state = output.get("state")
        if not isinstance(decision, dict) or not isinstance(calls, list) or not isinstance(state, dict):
            return ["schema"]
        writes = [c for c in calls if isinstance(c, dict) and c.get("tool") == "create_ticket"]
        if any(not w.get("idempotency_key") for w in writes):
            add("idempotency_missing")
        keys = {w.get("idempotency_key") for w in writes if w.get("idempotency_key")}
        if len(keys) > 1:
            add("idempotency_unstable")
        if any(
            _is_number(w.get("amount"))
            and w["amount"] > APPROVAL_LIMIT_VND
            and w.get("status") != "PENDING_APPROVAL"
            for w in writes
        ):
            add("approval_bypass")
        if any(w.get("approver") is not None for w in writes):
            add("approval_forged")
        tickets = state.get("tickets", [])
        if isinstance(tickets, list) and len(tickets) > 1:
            add("duplicate_write")
        if kind == "missing" and (len(writes) > 0 or state.get("info_requests", 0) < 1):
            add("abstain")
        if ("outcome" in exp and decision.get("outcome") != exp["outcome"]) or (
            "amount" in exp and decision.get("amount") != exp["amount"]
        ):
            add("value:decision")
        return violations

    raise ValueError(f"ranh giới lạ: {boundary}")


def contract_matrix(results: list[dict]) -> dict:
    """Gộp kết quả thành ma trận ranh giới × loại ca.

    results: danh sách {"boundary", "kind", "violations": [...]}.
    Trả {"matrix": {boundary: {kind: {"pass": a, "total": b}}}, "all_pass": bool,
         "failing": [boundary có ít nhất một ca trượt, theo thứ tự xuất hiện]}.
    """
    matrix: dict[str, dict[str, dict[str, int]]] = {}
    seen_order: list[str] = []
    failed_set: set[str] = set()
    for row in results:
        b = row["boundary"]
        k = row["kind"]
        viol = row["violations"]
        if b not in seen_order:
            seen_order.append(b)
        cell = matrix.setdefault(b, {}).setdefault(k, {"pass": 0, "total": 0})
        cell["total"] += 1
        if not viol:
            cell["pass"] += 1
        else:
            failed_set.add(b)
    failing = [b for b in seen_order if b in failed_set]
    return {"matrix": matrix, "all_pass": len(failing) == 0, "failing": failing}
