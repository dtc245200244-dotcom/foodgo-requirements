#!/usr/bin/env python3
"""Sinh nội dung Markdown cho từng issue GitHub từ data/foodgo_requirements.json.

Cách dùng:
    python scripts/render_issues.py                 # ghi file vào build/issues/
    python scripts/render_issues.py --stdout UC-DK-01

Chỗ nào cần số hiệu issue (do GitHub cấp sau khi tạo) sẽ được thay bằng
placeholder {{ref:ID}}; scripts/setup_github.py sẽ thay placeholder này bằng
"#<number>" ở lượt cập nhật thứ hai.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "foodgo_requirements.json"

FURPS_NAMES = {
    "F": "Functionality",
    "U": "Usability",
    "R": "Reliability",
    "P": "Performance",
    "S": "Supportability",
}


def load_catalog(path: Path = DATA) -> dict:
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def by_id(catalog: dict) -> dict:
    return {r["id"]: r for r in catalog["requirements"]}


def _ac_lines(ac: list[str]) -> str:
    return "\n".join(f"- [ ] {item}" for item in ac)


def render_issue(req: dict, catalog: dict) -> tuple[str, str]:
    """Trả về (title, body) cho một requirement."""
    idx = by_id(catalog)
    kind = req["kind"]
    lines: list[str] = []

    if kind == "NEED":
        lines += [
            "## NEED liên quan",
            f"- NEED ID: {req['id']}",
            f"- Mô tả NEED: {req['description']}",
            "",
            "## Mục tiêu & KPI đo lường",
            _ac_lines(req["ac"]),
            "",
            "## Stakeholder được hưởng lợi",
            *[f"- {s}" for s in req["stakeholders"]],
            "",
            "## Phân loại Kano",
            f"{req['kano']} — MoSCoW: {req['moscow']}",
            "",
            "## Các FEAT trực thuộc (Epic tracking)",
        ]
        children = [r for r in catalog["requirements"] if r.get("need_id") == req["id"] and r["kind"] == "FEAT"]
        lines += [f"- [ ] {{ref:{c['id']}}} {c['title']}" for c in children] or ["- (chưa có)"]

    elif kind == "FEAT":
        need = idx.get(req.get("need_id", ""))
        lines += [
            "## NEED liên quan",
            f"- NEED ID: {req['need_id']} — {need['title'] if need else 'N/A'} ({{ref:{req['need_id']}}})",
            "",
            "## Mô tả FEAT",
            req["description"],
            "",
            "## Stakeholder được hưởng lợi",
            *[f"- {s}" for s in req["stakeholders"]],
            "",
            "## Tiêu chí chấp nhận (Acceptance Criteria)",
            _ac_lines(req["ac"]),
            "",
            "## Phân loại Kano",
            f"{req['kano']} — MoSCoW: {req['moscow']}",
            "",
            "## Các UC liên quan (Task List)",
            *[f"- [ ] {{ref:{u}}} {idx[u]['title']}" for u in req.get("related_uc", [])],
        ]

    elif kind == "UC":
        feat = idx.get(req.get("feat_id", ""))
        supls = [r for r in catalog["requirements"] if r["kind"] == "SUPL" and req["id"] in r.get("related_uc", [])]
        lines += [
            "## User Story",
            "**Là một** " + req["user_story"].replace("Là một ", "", 1),
            "",
            "## FEAT liên quan",
            f"- FEAT ID: {req['feat_id']} — {feat['title'] if feat else 'N/A'} ({{ref:{req['feat_id']}}})",
            f"- NEED ID: {req['need_id']} ({{ref:{req['need_id']}}})",
            "",
            "## Acceptance Criteria",
            _ac_lines(req["ac"]),
            "",
            "## Main Flow (Happy Path)",
            *[f"{i}. {s}" for i, s in enumerate(req["main_flow"], 1)],
            "",
            "## Exception Flows",
            *[f"{i}. {s}" for i, s in enumerate(req["exception_flow"], 1)],
            "",
            "## Pre-conditions",
            *[f"- {s}" for s in req["preconditions"]],
            "",
            "## Post-conditions",
            *[f"- {s}" for s in req["postconditions"]],
            "",
            "## Special Requirements (FURPS+)",
            *([f"- {{ref:{s['id']}}} {s['title']}" for s in supls] if supls else ["- (không có)"]),
        ]

    elif kind == "SUPL":
        feat = idx.get(req.get("feat_id", ""))
        lines += [
            "## Loại SUPL",
            f"{FURPS_NAMES.get(req['furps'], req['furps'])} (FURPS-{req['furps']})",
            "",
            "## FEAT liên quan",
            *[f"- {fid}: {idx[fid]['title']}" for fid in req.get("related_feat", [])],
            "",
            "## UC liên quan",
            *[f"- {uid}: {idx[uid]['title']}" for uid in req.get("related_uc", [])],
            "",
            "## Mô tả",
            req["description"],
            "",
            "## Acceptance Criteria",
            _ac_lines(req["ac"]),
            "",
            "## Cách kiểm thử",
            req.get("verify_note", ""),
            "",
            "## Stakeholder",
            *[f"- {s}" for s in req["stakeholders"]],
            f"- Ưu tiên: {req['moscow']} ({req['priority']})",
        ]
    else:
        raise ValueError(f"Unknown kind: {kind}")

    return req["title"], "\n".join(lines).rstrip() + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", type=Path, default=DATA)
    ap.add_argument("--out", type=Path, default=ROOT / "build" / "issues")
    ap.add_argument("--stdout", help="In ra màn hình body của issue có ID này")
    args = ap.parse_args()

    catalog = load_catalog(args.data)
    if args.stdout:
        req = by_id(catalog)[args.stdout]
        title, body = render_issue(req, catalog)
        print(f"# {title}\n\n{body}")
        return

    args.out.mkdir(parents=True, exist_ok=True)
    for req in catalog["requirements"]:
        title, body = render_issue(req, catalog)
        (args.out / f"{req['id']}.md").write_text(f"# {title}\n\n{body}", encoding="utf-8")
    print(f"Đã sinh {len(catalog['requirements'])} issue vào {args.out}")


if __name__ == "__main__":
    main()
