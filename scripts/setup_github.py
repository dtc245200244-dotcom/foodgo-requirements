#!/usr/bin/env python3
"""Thiết lập toàn bộ hệ thống RM cho FoodGo trên GitHub bằng GitHub CLI (gh).

Script tạo:
  1. Labels (Loại yêu cầu, NEED, Ưu tiên, Trạng thái, FURPS+)
  2. Milestones (Phase 1/2/3)
  3. 26 issues: 3 NEED, 8 FEAT, 10 UC, 5 SUPL — kèm label, milestone, body đầy đủ
  4. Liên kết chéo: task list trong FEAT trỏ tới UC, tham chiếu UC → FEAT → NEED,
     SUPL → UC/FEAT (thay placeholder {{ref:ID}} bằng #<số issue>)
  5. GitHub Project (Kanban) và thêm toàn bộ issue vào project

Điều kiện:
  - Đã cài `gh` và `gh auth login` với scope `repo`, `project`.
  - Đang đứng trong thư mục gốc của repo đã được push lên GitHub, hoặc truyền --repo.

Ví dụ:
    python scripts/setup_github.py --repo OWNER/tms-requirements
    python scripts/setup_github.py --repo OWNER/tms-requirements --dry-run
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path

from render_issues import DATA, load_catalog, render_issue, ROOT

KIND_ORDER = ["NEED", "FEAT", "UC", "SUPL"]


def run(cmd: list[str], dry: bool = False) -> str:
    if dry:
        print("  [dry-run]", " ".join(cmd[:6]), "..." if len(cmd) > 6 else "")
        return ""
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if res.returncode != 0:
        raise RuntimeError(f"Lệnh thất bại: {' '.join(cmd)}\n{res.stderr.strip()}")
    return res.stdout.strip()


def gh_json(cmd: list[str]) -> object:
    return json.loads(run(cmd))


def ensure_labels(repo: str, catalog: dict, dry: bool) -> None:
    print("== 1. Labels ==")
    for lb in catalog["labels"]:
        run(["gh", "label", "create", lb["name"], "--repo", repo, "--color", lb["color"].lstrip("#"),
             "--description", lb.get("description", ""), "--force"], dry)


def ensure_milestones(repo: str, catalog: dict, dry: bool) -> None:
    print("== 2. Milestones ==")
    if dry:
        for m in catalog["milestones"]:
            print(f"  [dry-run] milestone: {m['title']}")
        return
    existing = {m["title"] for m in gh_json(["gh", "api", f"repos/{repo}/milestones?state=all", "--paginate"])}
    for m in catalog["milestones"]:
        if m["title"] in existing:
            print(f"  (đã có) {m['title']}")
            continue
        run(["gh", "api", f"repos/{repo}/milestones", "-f", f"title={m['title']}", "-f", f"description={m['description']}"])


def ensure_issues(repo: str, catalog: dict, dry: bool) -> dict[str, int]:
    print("== 3. Issues ==")
    existing: dict[str, int] = {}
    if not dry:
        for it in gh_json(["gh", "issue", "list", "--repo", repo, "--state", "all", "--limit", "500", "--json", "number,title"]):
            existing[it["title"]] = it["number"]

    nums: dict[str, int] = {}
    ordered = sorted(catalog["requirements"], key=lambda r: KIND_ORDER.index(r["kind"]))
    for req in ordered:
        title, body = render_issue(req, catalog)
        if title in existing:
            nums[req["id"]] = existing[title]
            print(f"  (đã có) #{existing[title]} {title}")
            continue
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".md", delete=False) as fh:
            fh.write(body)
            body_file = fh.name
        url = run(["gh", "issue", "create", "--repo", repo, "--title", title, "--body-file", body_file,
                   "--label", ",".join(req["labels"]), "--milestone", req["milestone"]], dry)
        if not dry:
            nums[req["id"]] = int(url.rstrip("/").split("/")[-1])
            print(f"  + #{nums[req['id']]} {title}")
        Path(body_file).unlink(missing_ok=True)
    return nums


def link_issues(repo: str, catalog: dict, nums: dict[str, int], dry: bool) -> None:
    print("== 4. Liên kết chéo (task list & tham chiếu) ==")
    ref = re.compile(r"\{\{ref:([A-Z]+-[A-Z0-9-]+)\}\}")
    for req in catalog["requirements"]:
        title, body = render_issue(req, catalog)
        new_body = ref.sub(lambda m: f"#{nums.get(m.group(1), '?')}", body)
        if dry:
            print(f"  [dry-run] cập nhật body {req['id']}")
            continue
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".md", delete=False) as fh:
            fh.write(new_body)
            body_file = fh.name
        run(["gh", "issue", "edit", str(nums[req["id"]]), "--repo", repo, "--body-file", body_file])
        Path(body_file).unlink(missing_ok=True)
    if not dry:
        print(f"  Đã cập nhật {len(catalog['requirements'])} issue với liên kết #number.")


def setup_project(repo: str, owner: str, catalog: dict, nums: dict[str, int], dry: bool) -> None:
    print("== 5. GitHub Project ==")
    title = "FoodGo — Requirement Board"
    if dry:
        print(f"  [dry-run] tạo project '{title}' và thêm {len(nums)} item")
        return
    projects = gh_json(["gh", "project", "list", "--owner", owner, "--format", "json", "--limit", "100"])
    proj = next((p for p in projects["projects"] if p["title"] == title), None)
    if proj is None:
        proj = json.loads(run(["gh", "project", "create", "--owner", owner, "--title", title, "--format", "json"]))
        print(f"  + Đã tạo project #{proj['number']} — {title}")
    else:
        print(f"  (đã có) project #{proj['number']} — {title}")

    for req in catalog["requirements"]:
        url = f"https://github.com/{repo}/issues/{nums[req['id']]}"
        run(["gh", "project", "item-add", str(proj["number"]), "--owner", owner, "--url", url])
    print(f"  Đã thêm {len(nums)} issue vào project (mặc định nằm ở cột đầu tiên / Status: Todo).")
    print(f"  👉 Mở https://github.com/users/{owner}/projects/{proj['number']} để tạo các view/cột theo docs/setup-guide.md")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", required=True, help="OWNER/REPO (repo phải tồn tại trước)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--skip-project", action="store_true")
    args = ap.parse_args()

    catalog = load_catalog(DATA)
    owner = args.repo.split("/")[0]
    ensure_labels(args.repo, catalog, args.dry_run)
    ensure_milestones(args.repo, catalog, args.dry_run)
    nums = ensure_issues(args.repo, catalog, args.dry_run)
    link_issues(args.repo, catalog, nums, args.dry_run)
    if not args.skip_project:
        setup_project(args.repo, owner, catalog, nums, args.dry_run)
    print("\n✅ Hoàn tất. Bước tiếp theo (thủ công trên giao diện web): tạo các view/cột Kanban,")
    print("   bật built-in automation và workflow — xem docs/setup-guide.md.")


if __name__ == "__main__":
    main()
