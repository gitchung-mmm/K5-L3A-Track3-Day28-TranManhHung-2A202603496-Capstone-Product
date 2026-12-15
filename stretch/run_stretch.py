"""Chạy bộ contract test ST1 trên stretch/my_product và ghi results/stretch_contracts.json."""
from __future__ import annotations

import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
if str(LAB) not in sys.path:
    sys.path.insert(0, str(LAB))

from logix.contract_runner import run_all
from logix.harness import load_parts
from starter.contracts import check_contract, contract_matrix


def run_stretch_contracts() -> dict:
    parts = load_parts("stretch.my_product")
    cases = json.loads((LAB / "stretch" / "contract_cases.json").read_text(encoding="utf-8"))
    rows = []
    for r in run_all(cases, parts):
        viol = ["crash"] if r["error"] else check_contract(r["boundary"], r["output"], r["case"])
        rows.append({
            "id": r["id"],
            "boundary": r["boundary"],
            "kind": r["kind"],
            "violations": viol,
            "error": r["error"],
            "note": r["case"]["note"],
        })
    mat = contract_matrix(rows)
    return {"matrix": mat["matrix"], "all_pass": mat["all_pass"], "failing": mat["failing"], "cases": rows}


def main() -> int:
    out = run_stretch_contracts()
    for r in out["cases"]:
        tag = "ĐẠT     " if not r["violations"] else "CHƯA ĐẠT"
        extra = "" if not r["violations"] else "  → " + ", ".join(r["violations"])
        print(f"{tag} {r['id']:<26} {r['note']}{extra}")
    print(f"\nRanh giới còn trượt: {', '.join(out['failing']) or 'không có'}")
    dest = LAB / "results" / "stretch_contracts.json"
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if out["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
