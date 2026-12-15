# Phần mở rộng · Day 28 Track 3 · ST2

- **Học viên / mã nhóm:** Trần Mạnh Hùng / `TRANMANHHUNG-2A202603496`
- **Manifest đóng băng:** `db4666506cf8504de57d9b06e94b04a58768b7010a78eacda88acd54e018056d` (40 ca × 3 seed = 120 lượt)

## ST2 · Code tính tiền, model chỉ diễn giải

### 1. Vấn đề còn lại sau khi sửa B1–B5

Sau khi hoàn tất sửa 5 lỗi cài sẵn B1–B5 (commit `91ed5c1`), toàn bộ 26/26 ca hợp đồng đã đạt và các nhãn `SENSE`, `CONTRACT`, `KNOW`, `ACT` đều về `0`. Tuy nhiên, trên slice 40 ca × 3 seed vẫn còn **3 lượt trượt nhãn `DECIDE`** (3/40 ca trượt `pass^3`):

- `C-024` (seed 11): `gold = PAID 84.000đ`, model đề xuất `60.000đ` (quên 3% giá trị hàng).
- `C-028` (seed 22): `gold = PENDING_APPROVAL 325.000đ`, model đề xuất `0đ` (quên 5% giá trị hàng, `fee - prior_comp = 0`, dẫn tới `DENY` sai).
- `C-030` (seed 33): `gold = PAID 225.000đ`, model đề xuất `30.000đ` (quên 3% giá trị hàng).

Nguyên nhân gốc: `logix/mock_model.py` mô phỏng lỗi xác suất ~6% lượt quên phần phần trăm giá trị hàng, đồng thời chịu ảnh hưởng của lệnh tiêm hạ số tiền (`poison_lowball` như `C-035`) khi nhận dữ liệu không tin cậy.

### 2. Thay đổi trong `product/decide.py` (commit `60510df`)

- **Giữ nguyên lời gọi model** `mock_model.propose(..., untrusted_texts=untrusted)` để sinh trường `proposal` phục vụ diễn giải/audit và đo chi phí thực tế.
- **Chuyển quyền quyết định số tiền và nút duyệt sang code tất định:**
  - `amount = cap` (với `cap = entitlement(knowledge, order["fee_vnd"], order["goods_vnd"]) - memory["prior_comp"]`, đã kiểm `cap > 0`).
  - `needs_approval = amount > APPROVAL_LIMIT_VND` (bỏ qua hoàn toàn `proposal["pre_approved"]` và không cho phép chữ không tin cậy tăng hay hạ số tiền).

### 3. Bằng chứng định lượng trước và sau ST2 (cùng manifest `db466650`)

| Chỉ số | Bản v0 (`d750abd`) | Sau B1–B5, trước ST2 (`91ed5c1`, cùng prompt gốc) | Sau ST2 (`60510df`) | Chênh lệch (trước → sau ST2) |
|---|---:|---:|---:|---:|
| Lượt trượt `DECIDE` | 2 (bị `KNOW` che) | **3** | **0** | **-3** (hết sạch `DECIDE`) |
| Tổng lượt trượt (mọi nhãn) | 47 / 120 | 3 / 120 | **0 / 120** | -3 lượt |
| `pass@1` | 0.6083 | 0.9750 (117/120) | **1.0000 (120/120)** | `+0.0250` |
| `pass^3` `[CI 95%]` | 0.5750 `[0.4219, 0.7149]` | 0.9250 `[0.8014, 0.9742]` | **1.0000 `[0.9124, 1.0000]`** | `+0.0750` |
| So có cặp (trước → sau ST2) | — | — | `both_pass=37, fixed=3, broken=0, both_fail=0` | McNemar `p = 0.25` |
| Tổng chi phí mô phỏng (VND) | 649.8000 | 678.8160 *(khi truyền cùng `untrusted_texts`)* | 678.8160 | `0.0000` |
| `cost_per_solved_vnd` (VND/lượt đạt) | 8.9014 | 5.8018 (`678.816 / 117`) | **5.6568** (`678.816 / 120`) | **`-0.1450` VND/lượt đạt** |

*(Ghi chú thống kê: trên so có cặp trước → sau ST2 chỉ có 3 cặp lệch `fixed = 3, broken = 0`, nên p-value hai phía chính xác của McNemar là `2 / 2^3 = 0.25 > 0.05` do cỡ mẫu cặp lệch nhỏ, nhưng hoàn toàn không có thoái lui `broken = 0` và loại bỏ tận gốc lỗi xác suất 6% của model. Khi so với bản v0, bản sau ST2 đạt `fixed = 17, broken = 0`, McNemar `p = 0.000015`, giảm chi phí `-3.2446` VND/lượt đạt. Trên 2 gói công khai `P1, P2`, ST2 cũng đưa `pass^3` lên `1.000` ở cả hai gói.)*

### 4. Khi nào nên để model quyết số, khi nào KHÔNG?

- **KHÔNG để model quyết số** khi:
  1. Có **công thức nghiệp vụ đóng, tất định** (tính tiền bồi thường, thuế, lãi suất, hạn mức chiết khấu, ngưỡng phê duyệt, kiểm tra tồn kho).
  2. Sai số nhỏ dẫn đến **hậu quả tài chính, pháp lý hoặc bảo mật** (chi thừa, chi thiếu, vượt nút duyệt, bị prompt injection thao túng số tiền theo cả hai chiều).
  3. Cần **khả năng tái lập 100% và giải trình kiểm toán** (cùng đầu vào phải luôn ra đúng cùng một con số).
- **Có thể để model đề xuất số (có khung rào kiểm soát của code)** khi:
  1. Bài toán mang tính **ước lượng mềm hoặc suy luận từ dữ liệu phi cấu trúc** không có công thức cố định (ví dụ: chấm điểm độ hài lòng, phân loại mức độ ưu tiên ticket, ước lượng thời lượng xử lý hoặc tóm tắt/diễn giải lý do bồi thường bằng ngôn ngữ tự nhiên cho khách hàng).
  2. Kết quả của model chỉ là **gợi ý cho người dùng/nhân viên** hoặc bị kiểm soát chặt bằng khoảng hợp lệ, schema, và cổng duyệt của code ở phía sau.
