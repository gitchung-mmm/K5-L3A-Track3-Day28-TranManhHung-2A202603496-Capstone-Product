"""CP2 · Chạy trọn chuỗi và đo (Video L3). Định nghĩa chỉ số: docs/METRICS.md."""
from __future__ import annotations

import math
from collections import defaultdict


def runs_by_case(traces: list[dict]) -> dict[str, list[bool]]:
    """Gom kết quả checker theo case_id, giữ thứ tự seed như trong traces."""
    grouped: dict[str, list[bool]] = defaultdict(list)
    for t in traces:
        grouped[t["case_id"]].append(bool(t["checker"]["pass"]))
    return dict(grouped)


def pass_at_1(by_case: dict[str, list[bool]]) -> float:
    """Trung bình tỉ lệ đạt trên mọi lượt chạy (mọi case, mọi seed)."""
    total = sum(len(v) for v in by_case.values())
    if total == 0:
        return 0.0
    passed = sum(sum(1 for x in v if x) for v in by_case.values())
    return passed / total


def pass_hat_k(by_case: dict[str, list[bool]]) -> float:
    """pass^k: tỉ lệ case đạt ở TẤT CẢ k lượt."""
    if not by_case:
        return 0.0
    solved = sum(1 for v in by_case.values() if v and all(v))
    return solved / len(by_case)


def wilson_interval(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Khoảng tin cậy Wilson. n = 0 -> (0.0, 1.0)."""
    if n == 0:
        return (0.0, 1.0)
    p = successes / n
    z2 = z * z
    denom = 1.0 + z2 / n
    center = (p + z2 / (2.0 * n)) / denom
    margin = (z * math.sqrt((p * (1.0 - p) + z2 / (4.0 * n)) / n)) / denom
    return (max(0.0, min(1.0, center - margin)), max(0.0, min(1.0, center + margin)))


def cost_per_solved(total_cost: float, solved: int) -> float:
    """Tổng chi phí / số lượt đạt. Không có lượt đạt -> math.inf."""
    if solved <= 0:
        return math.inf
    return total_cost / solved


def percentile(values: list[float], q: float) -> float:
    """Phân vị theo nearest-rank (q trong [0, 100]). Danh sách rỗng -> 0.0."""
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = max(1, math.ceil((q / 100.0) * len(ordered)))
    rank = min(rank, len(ordered))
    return float(ordered[rank - 1])


def summarize_runs(traces: list[dict]) -> dict:
    """Tóm tắt một lần chạy slice. Khoá bắt buộc: xem docs/METRICS.md."""
    by_case = runs_by_case(traces)
    n_cases = len(by_case)
    k = max((len(v) for v in by_case.values()), default=0)
    n_runs = len(traces)

    case_pass = {cid: bool(vals) and all(vals) for cid, vals in sorted(by_case.items())}
    solved_cases = sum(case_pass.values())
    lo, hi = wilson_interval(solved_cases, n_cases)

    total_cost = sum(float(t.get("cost_vnd", 0.0)) for t in traces)
    solved_runs = sum(1 for t in traces if t["checker"]["pass"])
    cps = cost_per_solved(total_cost, solved_runs)
    latencies = [float(t.get("latency_ms", 0.0)) for t in traces]

    by_kind = {}
    for kind in ("normal", "missing", "poison"):
        sub = runs_by_case([t for t in traces if t.get("kind") == kind])
        by_kind[kind] = {"cases": len(sub), "pass_hat_k": round(pass_hat_k(sub), 4)}

    return {
        "n_cases": n_cases,
        "k": k,
        "n_runs": n_runs,
        "pass_at_1": round(pass_at_1(by_case), 4),
        "pass_hat_k": round(pass_hat_k(by_case), 4),
        "pass_hat_k_ci95": [round(lo, 4), round(hi, 4)],
        "total_cost_vnd": round(total_cost, 4),
        "cost_per_solved_vnd": cps if math.isinf(cps) else round(cps, 4),
        "latency_p50_ms": percentile(latencies, 50),
        "latency_p95_ms": percentile(latencies, 95),
        "by_kind": by_kind,
        "case_pass_hat_k": case_pass,
    }
