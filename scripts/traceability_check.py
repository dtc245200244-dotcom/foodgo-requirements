#!/usr/bin/env python3
"""Kiểm tra traceability NEED → FEAT → UC → SUPL và phát hiện GAP.

Hai chế độ:
  1. json (mặc định): kiểm tra data/foodgo_requirements.json — chạy offline, không cần mạng.
  2. gh: đọc issues thật từ GitHub qua `gh issue list` (cần đã `gh auth login`) và
     kiểm tra các liên kết được ghi trong body issue.

Ví dụ:
    python scripts/traceability_check.py
    python scripts/traceability_check.py --source gh --repo OWNER/tms-requirements
    python scripts/traceability_check.py --out docs/traceability-report.md
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "foodgo_requirements.json"


# --------------------------------------------------------------------------- #
# Chế độ 1: kiểm tra trên catalog JSON
# --------------------------------------------------------------------------- #
def check_catalog(catalog: dict) -> tuple[list[str], dict]:
    reqs = catalog["requirements"]
    idx = {r["id"]: r for r in reqs}
    gaps: list[str] = []

    needs = [r for r in reqs if r["kind"] == "NEED"]
    feats = [r for r in reqs if r["kind"] == "FEAT"]
    ucs = [r for r in reqs if r["kind"] == "UC"]
    supls = [r for r in reqs if r["kind"] == "SUPL"]

    # NEED không có FEAT nào
    for need in needs:
        if not any(f.get("need_id") == need["id"] for f in feats):
            gaps.append(f"[GAP] {need['id']} không có FEAT trực thuộc")

    # FEAT: need hợp lệ + có ít nhất 1 UC + UC đó phải trỏ ngược lại
    for feat in feats:
        need = idx.get(feat.get("need_id", ""))
        if not need or need["kind"] != "NEED":
            gaps.append(f"[GAP] {feat['id']} trỏ tới NEED không hợp lệ: {feat.get('need_id')!r}")
        ucs_ref = feat.get("related_uc", [])
        if not ucs_ref:
            gaps.append(f"[GAP] {feat['id']} không có UC con nào (FEAT mồ côi)")
        for uid in ucs_ref:
            uc = idx.get(uid)
            if not uc or uc["kind"] != "UC":
                gaps.append(f"[GAP] {feat['id']} tham chiếu UC không tồn tại: {uid}")
            elif uc.get("feat_id") != feat["id"]:
                gaps.append(f"[GAP] {uid} được {feat['id']} liệt kê nhưng body UC lại ghi FEAT ID = {uc.get('feat_id')!r}")

    # UC: phải có FEAT cha hợp lệ, đúng NEED, và được FEAT cha liệt kê ngược lại
    for uc in ucs:
        feat = idx.get(uc.get("feat_id", ""))
        if not feat or feat["kind"] != "FEAT":
            gaps.append(f"[GAP] {uc['id']} không liên kết FEAT hợp lệ (FEAT ID = {uc.get('feat_id')!r})")
            continue
        if feat.get("need_id") != uc.get("need_id"):
            gaps.append(f"[GAP] {uc['id']} ghi NEED {uc.get('need_id')} nhưng FEAT {feat['id']} thuộc {feat.get('need_id')}")
        if uc["id"] not in feat.get("related_uc", []):
            gaps.append(f"[GAP] {uc['id']} trỏ tới {feat['id']} nhưng {feat['id']} chưa liệt kê UC này trong task list")

    # SUPL: phải liên kết ít nhất 1 UC và 1 FEAT hợp lệ, đúng NEED
    for supl in supls:
        if not supl.get("furps"):
            gaps.append(f"[GAP] {supl['id']} thiếu phân loại FURPS+")
        if not supl.get("related_uc"):
            gaps.append(f"[GAP] {supl['id']} chưa liên kết UC nào")
        for uid in supl.get("related_uc", []):
            uc = idx.get(uid)
            if not uc or uc["kind"] != "UC":
                gaps.append(f"[GAP] {supl['id']} tham chiếu UC không tồn tại: {uid}")
        if not supl.get("related_feat"):
            gaps.append(f"[GAP] {supl['id']} chưa liên kết FEAT nào")
        for fid in supl.get("related_feat", []):
            feat = idx.get(fid)
            if not feat or feat["kind"] != "FEAT":
                gaps.append(f"[GAP] {supl['id']} tham chiếu FEAT không tồn tại: {fid}")

    stats = {
        "NEED": len(needs),
        "FEAT": len(feats),
        "UC": len(ucs),
        "SUPL": len(supls),
        "total": len(reqs),
        "gaps": len(gaps),
    }
    return gaps, stats


def matrix_markdown(catalog: dict) -> str:
    reqs = catalog["requirements"]
    idx = {r["id"]: r for r in reqs}
    rows = ["| REQ ID | Loại | NEED | FEAT | UC | SUPL | MoSCoW | Ưu tiên | Milestone |",
            "|---|---|---|---|---|---|---|---|---|"]
    for need in [r for r in reqs if r["kind"] == "NEED"]:
        rows.append(f"| {need['id']} | NEED | {need['id']} | — | — | — | {need['moscow']} | {need['priority']} | {need['milestone']} |")
    for feat in [r for r in reqs if r["kind"] == "FEAT"]:
        ucs = ", ".join(feat.get("related_uc", []))
        rows.append(f"| {feat['id']} | FEAT | {feat['need_id']} | {feat['id']} | {ucs or '—'} | — | {feat['moscow']} | {feat['priority']} | {feat['milestone']} |")
    for uc in [r for r in reqs if r["kind"] == "UC"]:
        supl_ids = [s["id"] for s in reqs if s["kind"] == "SUPL" and uc["id"] in s.get("related_uc", [])]
        rows.append(f"| {uc['id']} | UC | {uc['need_id']} | {uc['feat_id']} | {uc['id']} | {', '.join(supl_ids) or '—'} | {uc['moscow']} | {uc['priority']} | {uc['milestone']} |")
    for supl in [r for r in reqs if r["kind"] == "SUPL"]:
        rows.append(f"| {supl['id']} | SUPL | {supl['need_id']} | {', '.join(supl.get('related_feat', []))} | {', '.join(supl.get('related_uc', []))} | {supl['id']} (FURPS-{supl['furps']}) | {supl['moscow']} | {supl['priority']} | {supl['milestone']} |")
    # đối chiếu ngược từ UC/FEAT
    rows += ["", "## Đối chiếu FEAT → UC (task list)", "",
             "| FEAT | UC con |", "|---|---|"]
    for feat in [r for r in reqs if r["kind"] == "FEAT"]:
        rows.append(f"| {feat['id']} | {', '.join(feat.get('related_uc', [])) or '—'} |")
    rows += ["", "## Đối chiếu UC → FEAT (body) và SUPL → UC", "",
             "| UC | FEAT trong body | SUPL liên quan |", "|---|---|---|"]
    for uc in [r for r in reqs if r["kind"] == "UC"]:
        supl_ids = [s["id"] for s in reqs if s["kind"] == "SUPL" and uc["id"] in s.get("related_uc", [])]
        rows.append(f"| {uc['id']} | {uc['feat_id']} | {', '.join(supl_ids) or '—'} |")
    return "\n".join(rows)


# --------------------------------------------------------------------------- #
# Chế độ 2: kiểm tra issues thật trên GitHub (dựa vào label + body)
# --------------------------------------------------------------------------- #
def gh_json(args: list[str]) -> list[dict]:
    out = subprocess.check_output(["gh", *args], text=True, encoding="utf-8")
    return json.loads(out)


def check_github(repo: str | None, limit: int = 500) -> tuple[list[str], dict]:
    base = ["issue", "list", "--state", "all", "--limit", str(limit),
            "--json", "number,title,body,labels,state"]
    if repo:
        base += ["--repo", repo]
    issues = gh_json(base)
    gaps: list[str] = []
    counts = {"need": 0, "feature": 0, "use-case": 0, "non-functional": 0}

    def labels_of(it: dict) -> set[str]:
        return {l["name"] for l in it.get("labels", [])}

    def kind_of(it: dict) -> str | None:
        ls = labels_of(it)
        for k in ("need", "feature", "use-case", "non-functional", "bug", "change-request"):
            if k in ls:
                return k
        return None

    uc_feat: dict[str, str] = {}
    feat_ucs: dict[str, list[str]] = {}
    items = []
    for it in issues:
        k = kind_of(it)
        if k in counts:
            counts[k] += 1
        m = re.search(r"\b((?:NEED|FEAT|SUPL-[FURPS])-\d+|UC-[A-Z]{2}-\d+)\b", it["title"])
        rid = m.group(1) if m else f"#{it['number']}"
        items.append((it, k, rid))

    for it, k, rid in items:
        body = it.get("body") or ""
        if k == "use-case":
            m = re.search(r"FEAT ID:\s*(FEAT-\d+)", body)
            uc_feat[rid] = m.group(1) if m else ""
            if not m:
                gaps.append(f"[GAP] #{it['number']} {rid}: UC không ghi FEAT ID trong body")
        elif k == "feature":
            feat_ucs[rid] = re.findall(r"\b(UC-[A-Z]{2}-\d+)\b", body)

    idx_feats = {rid for _, k, rid in items if k == "feature"}
    for rid, feat_id in uc_feat.items():
        if feat_id and feat_id not in idx_feats:
            gaps.append(f"[GAP] {rid}: FEAT ID {feat_id} không tồn tại trên GitHub")
        if feat_id and feat_id in feat_ucs and rid not in feat_ucs[feat_id]:
            gaps.append(f"[GAP] {rid} trỏ tới {feat_id} nhưng {feat_id} chưa liệt kê UC này trong task list")
    for it, k, rid in items:
        if k == "feature" and not feat_ucs.get(rid):
            gaps.append(f"[GAP] #{it['number']} {rid}: FEAT không có UC con nào")
        if k == "non-functional":
            body = it.get("body") or ""
            if not re.search(r"\bUC-[A-Z]{2}-\d+\b", body):
                gaps.append(f"[GAP] #{it['number']} {rid}: SUPL chưa liên kết UC nào")
            if not re.search(r"\bFEAT-\d+\b", body):
                gaps.append(f"[GAP] #{it['number']} {rid}: SUPL chưa liên kết FEAT nào")

    stats = {**counts, "total": len(issues), "gaps": len(gaps)}
    return gaps, stats


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", choices=["json", "gh"], default="json")
    ap.add_argument("--data", type=Path, default=DATA)
    ap.add_argument("--repo", help="OWNER/REPO (chỉ dùng với --source gh)")
    ap.add_argument("--out", type=Path, help="Ghi báo cáo Markdown ra file")
    ap.add_argument("--matrix-out", type=Path, help="Ghi ma trận traceability Markdown ra file")
    ap.add_argument("--no-fail", action="store_true", help="Luôn trả mã thoát 0 dù có GAP")
    args = ap.parse_args()

    if args.source == "json":
        catalog = json.loads(args.data.read_text(encoding="utf-8"))
        gaps, stats = check_catalog(catalog)
        matrix = matrix_markdown(catalog)
    else:
        gaps, stats = check_github(args.repo)
        matrix = ""

    lines = [
        "# Báo cáo kiểm tra Traceability — FoodGo",
        "",
        f"- Nguồn kiểm tra: `{args.source}`" + (f" (`{args.repo}`)" if args.repo else ""),
        f"- Tổng số yêu cầu: **{stats['total']}**",
        f"- Số GAP phát hiện: **{stats['gaps']}**",
        "",
        "## Kết quả",
        "",
    ]
    lines += [f"- {g}" for g in gaps] if gaps else ["- ✅ Không phát hiện GAP. Mọi UC đều liên kết FEAT hợp lệ; mọi FEAT có UC con; mọi SUPL liên kết đủ UC và FEAT."]
    if matrix:
        lines += ["", "## Ma trận traceability NEED → FEAT → UC → SUPL", "", matrix]
    report = "\n".join(lines) + "\n"

    print(report)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(report, encoding="utf-8")
    if args.matrix_out:
        args.matrix_out.parent.mkdir(parents=True, exist_ok=True)
        args.matrix_out.write_text(matrix + "\n", encoding="utf-8")
    return 1 if gaps and not args.no_fail else 0


if __name__ == "__main__":
    sys.exit(main())
