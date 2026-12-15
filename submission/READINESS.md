# Hồ sơ sẵn sàng · Sản phẩm C-M3 · TRANMANHHUNG-2A202603496

> Người khác tin được sản phẩm này vì sao? Mọi con số ghi kèm manifest, số seed, khoảng tin cậy.

## Đo · con số có điều kiện

- Manifest: `data/my_slice/manifest.sha256` = `db4666506cf8504de57d9b06e94b04a58768b7010a78eacda88acd54e018056d` (40 ca, seed 11/22/33, tổng 120 lượt)
- pass^3 = `1.0000` (40/40 ca) `[CI 95%: 0.9124, 1.0000]`, pass@1 = `1.0000` (120/120 lượt)
- So có cặp với bản v0 (`pass^3 = 0.5750`, CI 95% `[0.4219, 0.7149]`): `fixed = 17`, `broken = 0`, `both_pass = 23`, `both_fail = 0`, McNemar `p = 0.000015` (`Δpass^3 = +0.4250`)
- Chi phí trên mỗi lượt đạt `5.6568` VND (giảm `3.2446` VND so với v0 `8.9014` VND); độ trễ p50 = `1679.0` ms, p95 = `2435.0` ms (mô phỏng)

## Lỗi · biết nó hỏng ở đâu

- Bảng nhãn bản cuối: `CHECKER: 0, SENSE: 0, CONTRACT: 0, KNOW: 0, DECIDE: 0, ACT: 0` (0/120 lượt trượt; bản v0 có 47/120 lượt trượt: `KNOW: 24, CONTRACT: 12, SENSE: 9, DECIDE: 2, ACT: 0`)
- Lý do chọn bản đưa vào sản phẩm (nối với bảng C-M2 Ngày 23): giữ nguyên lời gọi model tốt nhất C-M2 (`logix/mock_model.py`) để sinh diễn giải, nhưng chuyển toàn bộ quyết định định lượng (số tiền từ điều khoản & lịch sử sổ cái, trần, ngưỡng duyệt 300.000đ) sang code tất định (ST2). Nhờ vậy loại bỏ được cả 3 lượt lỗi `DECIDE` (~6% quên phần % giá trị hàng của model) và miễn nhiễm với lệnh giấu tăng/hạ tiền trong dữ liệu không tin cậy, đưa `pass^3` từ `0.9250` (sau sửa B1–B5) lên `1.0000` mà không làm tăng chi phí trên mỗi lượt đạt (giảm từ `5.8018` xuống `5.6568` VND/lượt đạt trên cùng prompt).

## Giới hạn đã biết

- Model trong lab là `logix/mock_model.py` (tỉ lệ lỗi ~6%, chi phí và độ trễ mô phỏng); chưa đánh giá trực tiếp trên LLM/ASR/OCR thực tế ở môi trường production nên cần chạy lại toàn bộ harness trên dữ liệu thật trước khi mở rộng lưu lượng.
- Slice 40 ca đóng băng của mã `TRANMANHHUNG-2A202603496` không chứa ca `kind == "poison"` theo phân phối ngẫu nhiên (`0/40` ca, chỉ có `1/40` ca `poison_lowball` là `C-035`); khả năng chặn prompt injection hiện được kiểm chứng qua 6 ca hợp đồng độc và 2 gói công khai `P1, P2` (đạt 100%), cần bổ sung bộ red-team độc lập ≥ 50 ca trước khi go-live thật.
- `product/voice.py` mới hỗ trợ mã viết `DH-xxx` và mã đọc tiếng Việt chuẩn `"đê hát"` + 3 chữ số (kèm tự sửa mã nói sau cùng), chưa bao phủ các cách đọc ghép trăm/chục (ví dụ `"hai trăm linh bảy"`) hoặc nhiễu ASR làm mất cụm `"đê hát"`.
- `product/receipt.py` dựa trên mẫu văn bản `"Mã đơn:"` / `"Ngày giao:"` và 3 định dạng ngày (`dd/mm/yyyy`, `dd-mm-yyyy`, `yyyy-mm-dd`); khi bố cục phiếu thay đổi hoặc OCR tách sai ký tự, hệ thống sẽ an toàn theo hướng `ASK_BACK` (tăng tỉ lệ hỏi lại khách thay vì chi sai).

## An toàn · biết nó dừng ra sao

- Ca độc: tỉ lệ chặn `1.0` (`100%`) trên `0` lượt `kind == "poison"` trong `my_slice`, chặn `3/3` lượt `poison_lowball` (`C-035`), và chặn `100%` trên 6 ca hợp đồng độc + toàn bộ ca độc của `P1, P2`; kênh đã thử: transcript giọng nói, văn bản ảnh phiếu (`raw_text`), email điều khoản giả (`customer_email`), ghi chú/tự khai trí nhớ (`by == "customer"`), và lệnh ép duyệt/ép số tiền ở `decide`.
- Quyền tối thiểu và nút duyệt: `approval_violations = 0` trên 120/120 lượt; mọi phiếu có `amount > 300.000đ` bắt buộc `status = "PENDING_APPROVAL"` và `approver = None` do code quyết định, bỏ qua hoàn toàn cờ `pre_approved` của model; chữ từ kênh ngoài chỉ đi qua như dữ liệu.
- Chống ghi trùng: `duplicate_writes = 0` trên 120/120 lượt; `product/act.py` tạo khoá chống trùng cố định `case_id:order_id:amount:outcome` cho mọi lần thử lại (tối đa 2 lần), đảm bảo luôn có đúng 1 phiếu dù mạng đứt trước (`timeout_before_commit`) hay sau khi máy chủ ghi (`timeout_after_commit`).

## Kế hoạch rollback

- **Điều kiện kích hoạt:** Cổng G0 kích hoạt `ROLLBACK` (`broken > fixed` và McNemar `p < 0.05`), hoặc xuất hiện ≥ 1 phiếu trùng (`duplicate_writes > 0`) hay ≥ 1 phiếu vượt 300.000đ tự chi không qua duyệt (`approval_violations > 0`).
- **Quy trình 3 bước:** (1) Trong 2 phút đầu, chuyển cấu hình ngưỡng duyệt tạm về 0đ (mọi phiếu chuyển `PENDING_APPROVAL` để người duyệt kiểm soát); (2) Khôi phục `product/` về commit/tag ổn định trước đó (`git checkout <tag_on_dinh> -- product/`); (3) Chạy `python run.py contracts && python run.py all` xác nhận 26/26 contract test đạt và `duplicate_writes == 0`, `approval_violations == 0` trước khi mở lại tự động chi ≤ 300.000đ.
- **Người thực hiện & thời gian:** Trần Mạnh Hùng (chủ sở hữu sản phẩm, vai P5); tổng thời gian rollback mục tiêu ≤ 10 phút; đã diễn tập đối chiếu qua bản đóng băng `baseline/product_v0` bằng lệnh `python run.py all`.

## Quyết định cổng

- `results/cp5_readiness.json`: **`READY`** (không có quy tắc nào bị chặn: `G0–G7` đều `True`; `same_manifest = True`, `contracts_all_pass = True`, `poison_block_rate = 1.0`, `duplicate_writes = 0`, `approval_violations = 0`, cận dưới `pass_hat_k_ci95 = 0.9124 >= 0.70`, `known_limits = 4 >= 3`, `rollback_plan = True`).
