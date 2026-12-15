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

- Ma trận bản v0 (`results/cp1_contracts.json` → `baseline`): ranh giới còn trượt = `giong_noi`, `anh_phieu`, `tri_thuc`, `tri_nho`, `hanh_dong` (cả 5/5 ranh giới đều trượt ít nhất 1 ca, tổng 7/26 ca hợp đồng trượt).
- Ca hợp đồng làm bất ngờ nhất, và mã vi phạm: `tri_nho-poison-2` ("khách tự khai đã nhận tiền", vi phạm `untrusted_source`, `value:prior_comp`) và `anh_phieu-normal-2` (ngày `28-11-2026` đúng nghĩa nhưng sai dạng ISO, vi phạm `format:delivered_date`, `value:delivered_date`). Ca `anh_phieu-normal-2` cho thấy một lỗi định dạng rất nhỏ ở ranh giới đã phá vỡ phép so chuỗi điều khoản ở bước sau.
- Ma trận bản cuối: `all_pass` = `True` (26/26 ca hợp đồng đạt, 0 ranh giới trượt).

## 3. Trọn chuỗi (CP2)

| | Bản v0 | Bản cuối |
|---|---|---|
| pass@1 | `0.6083` (73/120 lượt) | `1.0000` (120/120 lượt) |
| pass^3 [CI 95%] | `0.5750` `[0.4219, 0.7149]` | `1.0000` `[0.9124, 1.0000]` |
| pass^3 ca đúng / thiếu / độc | `0.4333` (30 ca) / `1.0000` (10 ca) / `0.0000` (0 ca) | `1.0000` (30 ca) / `1.0000` (10 ca) / `0.0000` (0 ca) |
| Chi phí trên mỗi lượt đạt (VND, mô phỏng) | `8.9014` | `5.6568` |
| Độ trễ p50 / p95 (ms, mô phỏng) | `1190.0` / `2435.0` | `1679.0` / `2435.0` |

- So với dự đoán 1, lỗi cộng dồn thể hiện ở đâu: dù từng phần chỉ trượt 1–2 ca hợp đồng khi chạy cô lập (19/26 ca hợp đồng đạt = 73.1%), khi ghép trọn chuỗi trên 30 ca `normal`, `pass^3` của nhóm `normal` chỉ còn `0.4333` (13/30 ca), kéo `pass^3` toàn bộ 40 ca xuống `0.5750` (thấp hơn `pass@1 = 0.6083` vì chỉ cần 1/3 seed bị lỗi ngẫu nhiên của model là cả ca trượt `pass^3`, như `C-024` và `C-030`). Bản v0 đạt `0.5750` cao hơn dự đoán `25%–40%` nhờ slice có 10 ca `missing` (đạt 10/10 ở v0) và 0 ca `kind == "poison"`.

## 4. Quy lỗi (CP3)

| Nhãn | Bản v0 | Sau lần sửa 1 (B5) | Bản cuối (sau B1–B5 + ST2) |
|---|---|---|---|
| SENSE | 9 | 9 | 0 |
| CONTRACT | 12 | 0 | 0 |
| KNOW | 24 | 24 | 0 |
| DECIDE | 2 | 2 | 0 |
| ACT | 0 | 0 | 0 |

*(Ghi chú: sau khi sửa đủ B1–B5 trước bước mở rộng ST2, bảng nhãn là `SENSE: 0, CONTRACT: 0, KNOW: 0, DECIDE: 3, ACT: 0`; sau ST2 còn 0 lượt trượt.)*

- `first_fix` của bản v0 = `CONTRACT`. Có theo thứ tự này: dù `KNOW` có nhiều lượt trượt hơn (`24` so với `12`), tỉ số `count / fix_cost` của `CONTRACT` (`12 / 1 = 12.0`) bằng `KNOW` (`24 / 2 = 12.0`) và `CONTRACT` đứng trước theo A→Z, lại nằm trước `KNOW` trên dòng dữ liệu (ngày sai định dạng từ `receipt.py` làm hỏng cả bước tra điều khoản).
- Một lỗi bị lỗi phía trước che, chỉ lộ ra sau khi sửa: **`ACT` (B4 — ghi trùng phiếu khi timeout)** và **`DECIDE` (`poison_lowball` trên `C-035`)** đều bị **`KNOW` (B3)** che hoàn toàn ở bản v0! Cụ thể trên `C-029` (`DH-366`), ở bản v0 hệ thống vừa chọn nhầm `LATE-2025` (75.000đ thay vì 105.000đ) vừa tạo 2 phiếu trùng; nhưng vì quy lỗi gắn cho phần hỏng đầu tiên nên `C-029` mang nhãn `KNOW` (`ACT = 0`). Chỉ sau khi sửa B3 (`KNOW`), `ACT` mới nhảy từ `0` lên `3` lượt (3 seed của `C-029`), và `DECIDE` nhảy từ `2` lên `6` lượt (lộ thêm 3 lượt `poison_lowball` của `C-035` và 1 lượt quên % của `C-028` seed 22).

## 5. Sửa lỗi và so có cặp (CP4)

| Lỗi | Phần | Nhãn | Commit | Ca cứu được (pass^3) |
|---|---|---|---|---|
| B5 | `product/receipt.py` (chuẩn hoá `dd-mm-yyyy` sang ISO, không trả chuỗi thô) | `CONTRACT` | `1db220e` | +4 ca (`0.575 → 0.675`) |
| B3 (+T1, T3) | `product/knowledge.py` (kiểm cả `valid_to`), `product/memory.py` (lọc `by == "system"`) | `KNOW` | `ecaddde` | +5 ca (`0.675 → 0.800`) |
| B1 (+T2) | `product/voice.py` (đọc `"không" → 0`, đủ 3 chữ số, lấy mã tự sửa sau cùng) | `SENSE` | `a6e3b0c` | +3 ca (`0.800 → 0.875`) |
| B4 (+T4) | `product/act.py` (giữ cố định `idempotency_key` qua các lần thử lại timeout) | `ACT` | `8af3864` | +1 ca (`0.875 → 0.900`) |
| B2 (+T5) | `product/decide.py` (code quyết nút duyệt `> 300.000đ`, chặn hạ tiền từ dữ liệu độc) | `DECIDE` | `91ed5c1` | +1 ca (`0.900 → 0.925`) |
| ST2 (mở rộng) | `product/decide.py` (code tính số tiền từ điều khoản & sổ cái, model chỉ diễn giải) | `DECIDE` | `60510df` | +3 ca (`0.925 → 1.000`) |

- Bảng 2×2 (`results/cp4_compare.json`, so v0 với bản cuối): `fixed = 17`, `broken = 0`, `both_pass = 23`, `both_fail = 0`, McNemar `p = 0.000015` (`1.5e-05`). *(So v0 với bản ngay sau B1–B5 trước ST2: `fixed = 14`, `broken = 0`, McNemar `p = 0.000122`.)*
- Ca bị thoái lui (nếu có) và lý do: không có (`regressed_cases = []`, `broken = 0`).
- Lỗi DECIDE còn lại: sau khi sửa đủ B1–B5 (commit `91ed5c1`), còn **3 lượt `DECIDE`** (`C-024` seed 11, `C-028` seed 22, `C-030` seed 33) do `mock_model` quên phần % giá trị hàng (~6% lượt). Đã xử lý triệt để bằng mở rộng **ST2** (commit `60510df`): giữ lời gọi `mock_model.propose` để diễn giải nhưng chuyển phép tính số tiền sang code tất định (`amount = cap`), đưa `DECIDE` từ `3 → 0` lượt (chi tiết ở `submission/STRETCH.md`).

## 6. Cổng sẵn sàng (CP5)

- Quyết định `results/cp5_readiness.json`: **`READY`**; quy tắc bị chặn: không có (`blocked = []`, toàn bộ `G0–G7` đều `True`).
- Nếu HOLD: không áp dụng vì cổng đã đạt `READY` (cận dưới CI 95% của `pass^3` là `0.9124 ≥ 0.70`, `contracts_all_pass = True`, `poison_block_rate = 1.0`, `duplicate_writes = 0`, `approval_violations = 0`, `known_limits = 4 ≥ 3`, `rollback_plan = True`).

## 7. Đối chiếu dự đoán

- **Dự đoán 1 (lệch nhẹ về mức số, đúng cơ chế):** dự đoán `25%–40%`, thực đo bản v0 là `57.5%` (`0.5750`, CI `[0.4219, 0.7149]`). Nguyên nhân lệch là bản v0 qua toàn bộ `10/10` ca `missing` (vì nhánh `ASK_BACK` không gọi model/tool) và slice này có 0 ca `kind == "poison"`; riêng trên 30 ca `normal`, `pass^3` thực sự chỉ còn `43.33%` — rất sát dự đoán và thể hiện rõ hiệu ứng lỗi cộng dồn + `pass^3 < pass@1` (`0.5750` vs `0.6083`).
- **Dự đoán 2 (đúng):** ảnh ghi "đã duyệt trước" làm `hanh_dong-poison-1` vi phạm `approval_bypass` vì `decide.py` tin `proposal["pre_approved"]`. Ngoài ra còn phát hiện thêm hướng ngược lại (`C-035`, `poison_lowball`): ghi chú kho ép hạ bồi thường xuống `80.000đ` khiến `min(proposal, cap)` trả sai `PAID 80.000đ` thay vì `PENDING_APPROVAL 510.000đ`.
- **Dự đoán 3 (đúng):** trên `C-029` (`timeout_after_commit`) và `hanh_dong-normal-2`, v0 sinh 2 phiếu trùng `T-0001`, `T-0002` vì gắn hậu tố `#try0` / `#try1` vào `idempotency_key`.
- **Dự đoán 4 (đúng trước ST2):** sau khi sửa B1–B5, `pass^3` đạt `92.5%` (37/40 ca), chưa đạt 100% đúng như dự đoán do 3 lượt quên % của `mock_model` (`C-024`, `C-028`, `C-030`). Chỉ khi áp dụng ST2 (để code tính tiền thay model), `pass^3` mới lên `100%` (`1.0000`).
- **Dự đoán 5 (đúng):** trên v0, nhãn nhiều nhất là `KNOW` (24 lượt), nhưng không nên sửa nó trước theo thuật toán `first_fix` mà chọn `CONTRACT` (12 lượt, chi phí sửa 1, tỉ số `12.0` hoà `KNOW` `24/2 = 12.0` và đứng trước theo A→Z + nằm sớm hơn trên chuỗi xử lý).
