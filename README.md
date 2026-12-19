# FoodGo — Requirements Management trên GitHub

Repo cho Bài 1 (Bài tập nhóm 2–3 sinh viên): thiết lập hệ thống RM cho **FoodGo — ứng dụng đặt đồ ăn trực tuyến** bằng GitHub Issues & Projects.

## Cấu trúc

```text
foodgo-requirements/
├── README.md
├── .github/
│   ├── ISSUE_TEMPLATE/
│   │   ├── feature-request.md   # FEAT / NEED / SUPL
│   │   ├── user-story.md        # UC
│   │   ├── bug-report.md        # Bug
│   │   └── config.yml
│   └── workflows/
│       └── check-traceability.yml   # (g) quét GAP hằng tuần
├── data/foodgo_requirements.json    # 2 NEED, 4 FEAT, 5 UC, 3 SUPL
├── scripts/
│   ├── render_issues.py             # sinh body issue từ JSON
│   ├── setup_github.py              # tạo labels, milestones, issues, project
│   └── traceability_check.py        # kiểm tra GAP (offline hoặc --source gh)
└── docs/
    ├── traceability-matrix.md       # ma trận NEED → FEAT → UC → SUPL
    └── traceability-report.md       # kết quả kiểm tra GAP (0 GAP)
```

## Bản đồ yêu cầu

| Tầng | ID | Tên | Liên kết |
|---|---|---|---|
| NEED | NEED-01 | Đặt món nhanh, ít thao tác | ← FEAT-01, FEAT-02 |
| NEED | NEED-02 | Giao hàng minh bạch, đúng hẹn | ← FEAT-03, FEAT-04 |
| FEAT | FEAT-01 | Tìm kiếm & xem thực đơn theo nhà hàng | NEED-01 → UC-DH-01 |
| FEAT | FEAT-02 | Giỏ hàng & đặt món một chạm | NEED-01 → UC-DH-02 |
| FEAT | FEAT-03 | Theo dõi đơn hàng realtime trên bản đồ | NEED-02 → UC-DH-03 |
| FEAT | FEAT-04 | Thông báo trạng thái đơn & đánh giá sau giao | NEED-02 → UC-DH-04, UC-DH-05 |
| SUPL | SUPL-P-01 | Hiệu năng: tìm kiếm & bản đồ ≤ 1s với 2.000 CCU | FEAT-01, FEAT-03 · UC-DH-01, UC-DH-03 |
| SUPL | SUPL-R-01 | Độ tin cậy: vị trí tài xế cập nhật mỗi 5s, chịu mất kết nối | FEAT-03 · UC-DH-03 |
| SUPL | SUPL-U-01 | Khả dụng: đặt món ≤ 3 bước, một tay trên mobile, WCAG AA | FEAT-01, FEAT-02 · UC-DH-01, UC-DH-02 |

Tổng: **14 issue** (2 NEED + 4 FEAT + 5 UC + 3 SUPL) — đáp ứng "ít nhất 12 issue" của đề bài.

## Chạy nhanh (offline)

```powershell
python scripts/traceability_check.py --out docs/traceability-report.md --matrix-out docs/traceability-matrix.md
python scripts/render_issues.py --out build/issues
python scripts/setup_github.py --repo OWNER/foodgo-requirements --dry-run
```

## Triển khai thật lên GitHub

```powershell
gh auth login
gh auth refresh -s project
git init -b main; git add .; git commit -m "feat: he thong RM cho FoodGo"
gh repo create OWNER/foodgo-requirements --public --source . --push
python scripts/setup_github.py --repo OWNER/foodgo-requirements
```

Sau đó làm theo hướng dẫn trong [`../bao_cao_bai_1.md`](../bao_cao_bai_1.md) để cấu hình Kanban 5 cột, built-in automation và chụp màn hình.
