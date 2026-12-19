# Báo cáo kiểm tra Traceability — FoodGo

- Nguồn kiểm tra: `json`
- Tổng số yêu cầu: **14**
- Số GAP phát hiện: **0**

## Kết quả

- ✅ Không phát hiện GAP. Mọi UC đều liên kết FEAT hợp lệ; mọi FEAT có UC con; mọi SUPL liên kết đủ UC và FEAT.

## Ma trận traceability NEED → FEAT → UC → SUPL

| REQ ID | Loại | NEED | FEAT | UC | SUPL | MoSCoW | Ưu tiên | Milestone |
|---|---|---|---|---|---|---|---|---|
| NEED-01 | NEED | NEED-01 | — | — | — | Must-have | P0-Critical | Sprint 1 — Đặt món |
| NEED-02 | NEED | NEED-02 | — | — | — | Must-have | P0-Critical | Sprint 2 — Giao hàng |
| FEAT-01 | FEAT | NEED-01 | FEAT-01 | UC-DH-01 | — | Must-have | P0-Critical | Sprint 1 — Đặt món |
| FEAT-02 | FEAT | NEED-01 | FEAT-02 | UC-DH-02 | — | Must-have | P0-Critical | Sprint 1 — Đặt món |
| FEAT-03 | FEAT | NEED-02 | FEAT-03 | UC-DH-03 | — | Must-have | P0-Critical | Sprint 2 — Giao hàng |
| FEAT-04 | FEAT | NEED-02 | FEAT-04 | UC-DH-04, UC-DH-05 | — | Should-have | P2-Medium | Sprint 3 — Hoàn thiện |
| UC-DH-01 | UC | NEED-01 | FEAT-01 | UC-DH-01 | SUPL-P-01, SUPL-U-01 | Must-have | P0-Critical | Sprint 1 — Đặt món |
| UC-DH-02 | UC | NEED-01 | FEAT-02 | UC-DH-02 | SUPL-U-01 | Must-have | P0-Critical | Sprint 1 — Đặt món |
| UC-DH-03 | UC | NEED-02 | FEAT-03 | UC-DH-03 | SUPL-P-01, SUPL-R-01 | Must-have | P0-Critical | Sprint 2 — Giao hàng |
| UC-DH-04 | UC | NEED-02 | FEAT-04 | UC-DH-04 | — | Should-have | P2-Medium | Sprint 3 — Hoàn thiện |
| UC-DH-05 | UC | NEED-02 | FEAT-04 | UC-DH-05 | — | Could-have | P3-Low | Sprint 3 — Hoàn thiện |
| SUPL-P-01 | SUPL | NEED-01 | FEAT-01, FEAT-03 | UC-DH-01, UC-DH-03 | SUPL-P-01 (FURPS-P) | Should-have | P1-High | Sprint 3 — Hoàn thiện |
| SUPL-R-01 | SUPL | NEED-02 | FEAT-03 | UC-DH-03 | SUPL-R-01 (FURPS-R) | Should-have | P1-High | Sprint 2 — Giao hàng |
| SUPL-U-01 | SUPL | NEED-01 | FEAT-01, FEAT-02 | UC-DH-01, UC-DH-02 | SUPL-U-01 (FURPS-U) | Should-have | P1-High | Sprint 3 — Hoàn thiện |

## Đối chiếu FEAT → UC (task list)

| FEAT | UC con |
|---|---|
| FEAT-01 | UC-DH-01 |
| FEAT-02 | UC-DH-02 |
| FEAT-03 | UC-DH-03 |
| FEAT-04 | UC-DH-04, UC-DH-05 |

## Đối chiếu UC → FEAT (body) và SUPL → UC

| UC | FEAT trong body | SUPL liên quan |
|---|---|---|
| UC-DH-01 | FEAT-01 | SUPL-P-01, SUPL-U-01 |
| UC-DH-02 | FEAT-02 | SUPL-U-01 |
| UC-DH-03 | FEAT-03 | SUPL-P-01, SUPL-R-01 |
| UC-DH-04 | FEAT-04 | — |
| UC-DH-05 | FEAT-04 | — |
