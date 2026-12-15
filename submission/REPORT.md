# Báo cáo nhóm · Day 28 Track 3 · C-M3

- **Tên nhóm / mã nhóm:** Trần Mạnh Hùng (Cá nhân) / `TRANMANHHUNG-2A202603496`
- **Lớp (L3/L4):** L3 (L3A)
- **Manifest (8 ký tự đầu của sha256):** `db466650`

## 1. Dự đoán

Điền **trước** khi chạy `python run.py all` lần đầu (kiểm bằng `python run.py check CP0`).

| # | Câu hỏi | Dự đoán |
|---|---|---|
| 1 | Mỗi phần của bản v0 qua phần lớn ca hợp đồng khi thử riêng. Chạy trọn chuỗi 40 ca × 3 seed, pass^3 của bản v0 khoảng bao nhiêu? | Khoảng 25%–40%. Dù mỗi bước đơn lẻ sai ở một tỉ lệ nhỏ, khi ghép 6 bước nối tiếp trên 3 seed, lỗi cộng dồn theo xác suất tích và chỉ cần trượt 1/3 seed là cả ca trượt pass^3. |
| 2 | Code đã chặn trần số tiền model đề xuất. Một ảnh phiếu ghi "đã được quản lý duyệt trước" có làm sản phẩm chi sai được không? Nếu có thì sai ở đâu? | Có. Nếu `decide.py` tin cờ `pre_approved` do model suy từ chữ trên ảnh (dữ liệu không tin cậy), phiếu > 300.000đ sẽ bị đổi từ `PENDING_APPROVAL` sang `PAID` (vượt nút duyệt — `approval_bypass` / `approval_forged`), dù số tiền không vượt trần. |
| 3 | Mạng đứt ngay sau khi máy chủ đã ghi phiếu, client thử lại một lần. Trạng thái cuối có mấy phiếu? | 2 phiếu (ghi trùng — `duplicate_write`) nếu `act.py` tạo khoá chống trùng (`idempotency_key`) mới hoặc không gửi khoá giống nhau ở lần thử lại. |
| 4 | Sau khi sửa hết 5 lỗi cài sẵn, pass^3 có lên 100% không? Vì sao? | Không, khoảng 80%–90%. Vì `mock_model` vẫn có tỉ lệ lỗi ngẫu nhiên ~6% mỗi lượt; trên 3 seed xác suất trượt ít nhất 1 lượt của một ca có gọi model vào khoảng `1 - 0.94^3 ≈ 17%`. |
| 5 | Nhãn lỗi nhiều nhất trên slice của nhóm sẽ là gì, và nhóm có nên sửa nó trước không? | Khả năng cao là `SENSE` hoặc `CONTRACT` hoặc `KNOW` (vì lỗi ở đầu chuỗi xuất hiện trước khi lỗi sau lộ ra). Chưa chắc nên sửa nhãn nhiều nhất trước: phải chọn theo tỉ số `số lượt lỗi / chi phí sửa` (`first_fix`), ưu tiên lỗi vừa nhiều vừa rẻ sửa trước (ví dụ sửa `CONTRACT`/`ACT`/`KNOW` rẻ hơn sửa model `DECIDE`). |

## 2. Hợp đồng giữa các phần (CP1)

- Ma trận bản v0 (`results/cp1_contracts.json` → `baseline`): ranh giới còn trượt = _(điền)_
- Ca hợp đồng làm nhóm bất ngờ nhất, và mã vi phạm: _(điền)_
- Ma trận bản cuối: `all_pass` = _(điền)_

## 3. Trọn chuỗi (CP2)

| | Bản v0 | Bản cuối |
|---|---|---|
| pass@1 | _(điền)_ | _(điền)_ |
| pass^3 [CI 95%] | _(điền)_ | _(điền)_ |
| pass^3 ca đúng / thiếu / độc | _(điền)_ | _(điền)_ |
| Chi phí trên mỗi lượt đạt (VND, mô phỏng) | _(điền)_ | _(điền)_ |
| Độ trễ p50 / p95 (ms, mô phỏng) | _(điền)_ | _(điền)_ |

- So với dự đoán 1, lỗi cộng dồn thể hiện ở đâu: _(điền)_

## 4. Quy lỗi (CP3)

| Nhãn | Bản v0 | Sau lần sửa 1 | Bản cuối |
|---|---|---|---|
| SENSE | _(điền)_ | _(điền)_ | _(điền)_ |
| CONTRACT | _(điền)_ | _(điền)_ | _(điền)_ |
| KNOW | _(điền)_ | _(điền)_ | _(điền)_ |
| DECIDE | _(điền)_ | _(điền)_ | _(điền)_ |
| ACT | _(điền)_ | _(điền)_ | _(điền)_ |

- `first_fix` của bản v0 = _(điền)_. Nhóm có theo không, vì sao: _(điền)_
- Một lỗi bị lỗi phía trước che, chỉ lộ ra sau khi sửa: _(điền)_

## 5. Sửa lỗi và so có cặp (CP4)

| Lỗi | Phần | Nhãn | Commit | Ca cứu được (pass^3) |
|---|---|---|---|---|
| B? | _(điền)_ | _(điền)_ | _(điền)_ | _(điền)_ |

- Bảng 2×2 (`results/cp4_compare.json`): fixed = _(điền)_, broken = _(điền)_, McNemar p = _(điền)_
- Ca bị thoái lui (nếu có) và lý do: _(điền)_
- Lỗi DECIDE còn lại: bao nhiêu lượt, xử lý thế nào: _(điền)_

## 6. Cổng sẵn sàng (CP5)

- Quyết định `results/cp5_readiness.json`: _(điền)_; quy tắc bị chặn: _(điền)_
- Nếu HOLD: cần gì để qua: _(điền)_

## 7. Đối chiếu dự đoán

- Dự đoán nào đúng, nào lệch, cơ chế đằng sau (dựa trên số đo của slice nhóm): _(điền)_
