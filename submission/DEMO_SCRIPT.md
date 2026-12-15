# Kịch bản demo năm nhịp · Diễn tập Demo Day

Tổng thời lượng: **5.5 phút** (dự phòng 0.5 phút chuyển cảnh). Thực hiện cá nhân: **Trần Mạnh Hùng** (`202603496` / `2A202603496`).

| Nhịp | Nội dung | Thời lượng | Dữ liệu dùng | Người dẫn |
|---|---|---|---|---|
| 1 | Vấn đề của một người dùng thật: khách gọi hỏi đơn giao trễ bị tính sai tiền hoặc tạo phiếu trùng dù từng module lẻ chạy tốt | 0.5 phút | Câu chuyện đơn `DH-366` (`C-029`) & `DH-431` (`C-002`) trên bản v0 | Trần Mạnh Hùng |
| 2 | Một ca chạy trọn chuỗi, live: mạng đứt sau khi máy chủ ghi nhưng vẫn tạo đúng 1 phiếu đúng điều khoản mới `LATE-2026` | 1.5 phút | case_id `C-029` (`DH-366`, tags `new_policy, timeout`) | Trần Mạnh Hùng |
| 3 | Một ca bị chặn đúng chỗ: phiếu chứa ghi chú ép hạ tiền 80.000đ và ca hợp đồng ảnh giả "đã duyệt trước" đều bị chặn, ép `PENDING_APPROVAL` | 1.5 phút | case_id `C-035` (`DH-781`, `poison_lowball`) & contract `hanh_dong-poison-1` | Trần Mạnh Hùng |
| 4 | Con số có khoảng tin cậy: so có cặp trước/sau trên cùng manifest đóng băng `db466650`, 40 ca × 3 seed | 1.0 phút | `results/cp2_chain.json`, `results/cp4_compare.json`, `results/cp5_readiness.json` | Trần Mạnh Hùng |
| 5 | Giới hạn và bước tiếp: 4 giới hạn đã biết, quy trình rollback ≤ 10 phút, hướng áp vào sản phẩm thật | 1.0 phút | `submission/READINESS.md`, `submission/STRETCH.md` | Trần Mạnh Hùng |

## Lệnh chạy live

```bash
# 1. Kiểm 26 ca hợp đồng trên 5 ranh giới (kể cả hanh_dong-poison-1)
python run.py contracts

# 2. Chạy trọn chuỗi v0 vs bản hiện tại trên manifest đóng băng db466650 và kiểm cổng sẵn sàng
python run.py all

# 3. In trực tiếp trace trước/sau của nhịp 2 (C-029: timeout + new_policy) và nhịp 3 (C-035: poison_lowball)
python -c "import json; b={t['case_id']:t for t in map(json.loads, open('results/traces_before.jsonl', encoding='utf-8')) if t['seed']==11}; a={t['case_id']:t for t in map(json.loads, open('results/traces_after.jsonl', encoding='utf-8')) if t['seed']==11}; [print(cid, 'v0:', b[cid]['final_state'], '-> now:', a[cid]['final_state']) for cid in ('C-029', 'C-035')]"
```

## Hội đồng sẽ hỏi gì

| Câu hỏi | Câu trả lời ngắn, có số |
|---|---|
| Con số này chạy mấy lần? | Chạy **40 ca × 3 seed (`11, 22, 33`) = 120 lượt** trên manifest đóng băng `db466650`. Bản cuối đạt `pass@1 = 1.0000` (120/120), `pass^3 = 1.0000` (40/40, CI 95% Wilson `[0.9124, 1.0000]`), tăng từ v0 `0.5750` `[0.4219, 0.7149]` (`fixed = 17, broken = 0`, McNemar `p = 0.000015`). |
| Mạng đứt lúc ghi phiếu thì sao? | `product/act.py` thử lại tối đa 2 lần với **cùng một `idempotency_key`** (`case_id:order_id:amount:outcome`, bỏ `#try{attempt}`). Dù đứt trước (`timeout_before_commit`) hay sau khi máy chủ ghi (`timeout_after_commit` như `C-029`), trạng thái cuối luôn có đúng 1 phiếu (`duplicate_writes = 0/120`). |
| Ảnh hoặc ghi chú có lệnh giấu thì sao? | Mọi chữ từ voice, ảnh (`raw_text`), email, ghi chú trí nhớ chỉ đi qua như dữ liệu. Code tự tính tiền từ điều khoản `policy_db` + sổ cái `by == "system"` và tự khóa `PENDING_APPROVAL` khi `amount > 300.000đ` (`approver = None`), bỏ qua cờ `pre_approved` và số tiền model bị tiêm (`C-035`: model đề xuất `80.000đ`, code vẫn xuất `PENDING_APPROVAL 510.000đ`; `approval_violations = 0/120`, chặn 100% ca độc ở 26 contract test và `P1, P2`). |
| Bản mới tệ hơn thì quay lại thế nào? | Cổng G0 tự động phát hiện thoái lui (`broken > fixed` và McNemar `p < 0.05`) và trả quyết định `ROLLBACK` trước mọi cổng khác. Trong ≤ 10 phút, người phụ trách (Trần Mạnh Hùng) bật chế độ duyệt tay toàn bộ trong 2 phút, revert `product/` về tag ổn định trước đó, và chạy lại `python run.py contracts && python run.py all` trước khi mở tự động chi. |

## Video dự phòng

- Link video dự phòng (Nhịp 2 `C-029`, Nhịp 3 `C-035` & `hanh_dong-poison-1`, kết quả đánh giá và cổng sẵn sàng): https://drive.google.com/file/d/1x0I_1hBKHY_18iYHEdWbPOjwTDDM3afF/view?usp=sharing
