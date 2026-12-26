# Transaction, rollback và đồng thời

Tài liệu này chứng minh hai điều:

- **Rollback:** một thao tác gồm nhiều lệnh ghi, nếu có một lệnh lỗi thì không lệnh nào được giữ lại.
- **Đồng thời:** nhiều yêu cầu gửi cùng lúc cho một vi phạm thì chỉ một lần nộp phạt thành công.

## Môi trường và cách chạy

- CSDL thử dựng mới: nạp `schema.sql`, `seed.sql`, chạy `alembic upgrade head` (phiên bản `0005`), rồi `backend/scripts/set_demo_passwords.py`.
- Các ca dưới đây chạy ngày 26/12/2026 trên PostgreSQL 18.6 (Windows), backend chạy bằng `uvicorn`, gọi API bằng `curl`. Hệ thống triển khai và CI dùng PostgreSQL 16; CI chạy lại các test ở mục 4 trên bản 16.
- Mức cô lập mặc định của PostgreSQL: `READ COMMITTED`.
- Phần trả về của API và `psql` dán nguyên văn. Mã tự tăng, mã giao dịch và phí chậm nộp sẽ khác khi chạy lại.
- Trong lệnh `curl`: `$API` là `http://127.0.0.1:<cổng>/api`; `$OWNER`, `$REGISTRAR` là token của `bao.truong` (chủ xe) và `canbo_dk01` (cán bộ đăng ký).

## Tổng hợp

| Ca | Tình huống | Mong đợi | Thực tế | Kết luận |
| --- | --- | --- | --- | --- |
| R1 | Duyệt hồ sơ đăng ký với biển số đã có | HTTP 409, không bảng nào đổi | HTTP 409, không bảng nào đổi | Đạt |
| R2 | Lỗi ở giữa giao dịch, sau khi đã ghi hai bảng | Hai lệnh ghi trước bị hủy theo | Hai lệnh ghi trước bị hủy theo | Đạt |
| C1 | 5 yêu cầu nộp phạt cùng lúc cho một vi phạm | 1 lần HTTP 200, 4 lần HTTP 409, 1 giao dịch thành công | Đúng như mong đợi | Đạt |
| C2 | Quan sát 5 yêu cầu chờ khóa hàng | Cả 5 phải chờ, sau đó chỉ một thành công | Đúng như mong đợi | Đạt |

## 1. Mỗi thao tác là một transaction

Các hàm ghi dữ liệu trong `backend/app/services` chạy bên trong `tx()` (`backend/app/db/session.py`). Thoát bình thường thì `COMMIT`, có lỗi thì `ROLLBACK`. Lỗi trùng dữ liệu và lỗi luật nghiệp vụ được đổi thành HTTP 409 kèm thông báo dễ hiểu.

Duyệt đăng ký xe mới (`approve_request`) ghi 5 bảng trong một transaction:

1. `INSERT vehicles`: tạo xe với biển số vừa cấp.
2. `INSERT ownership_history`: ghi chủ xe đầu tiên.
3. `UPDATE registration_requests`: chuyển hồ sơ sang Đã duyệt.
4. `INSERT vehicle_status_history`: ghi sự kiện đăng ký.
5. `INSERT audit_log`: ghi nhật ký thao tác của cán bộ.

## 2. Rollback

Câu lệnh xem trạng thái, dùng trước và sau mỗi ca (hồ sơ thử có mã 11, số khung `MC22KHUNG01`):

```sql
SELECT status, vehicle_id, reviewer_id FROM registration_requests WHERE request_id = 11;
SELECT (SELECT count(*) FROM vehicles) AS vehicles,
       (SELECT count(*) FROM ownership_history) AS ownership_history,
       (SELECT count(*) FROM vehicle_status_history) AS vehicle_status_history,
       (SELECT count(*) FROM audit_log) AS audit_log,
       (SELECT count(*) FROM vehicles WHERE chassis_number = 'MC22KHUNG01') AS xe_moi;
```

### R1. Duyệt hồ sơ với biển số đã tồn tại

Thao tác: chủ xe gửi hồ sơ đăng ký, cán bộ duyệt với biển số `59X3-123.45` (đang thuộc xe 1).

```bash
curl -s -w ' -> HTTP %{http_code}\n' -X POST $API/requests/registration \
  -H "Authorization: Bearer $OWNER" -H 'Content-Type: application/json' \
  -d '{"vehicle_type_id":1,"chassis_number":"MC22KHUNG01","engine_number":"MC22MAY01","manufacture_year":2024}'
curl -s -w ' -> HTTP %{http_code}\n' -X POST $API/requests/11/approve \
  -H "Authorization: Bearer $REGISTRAR" -H 'Content-Type: application/json' \
  -d '{"plate_number":"59X3-123.45"}'
```

Kết quả mong đợi: HTTP 409. Hồ sơ vẫn Chờ duyệt, không có xe mới, số dòng 4 bảng còn lại không đổi.

Kết quả thực tế:

```text
{"request_id":11,"status":"pending_approval"} -> HTTP 201
{"detail":"Biển số đã tồn tại"} -> HTTP 409
```

| Dữ liệu | Trước khi duyệt | Sau khi duyệt lỗi |
| --- | --- | --- |
| Hồ sơ 11: `status` | `pending_approval` | `pending_approval` |
| Hồ sơ 11: `vehicle_id`, `reviewer_id` | trống | trống |
| Số dòng `vehicles` | 9 | 9 |
| Số dòng `ownership_history` | 10 | 10 |
| Số dòng `vehicle_status_history` | 11 | 11 |
| Số dòng `audit_log` | 0 | 0 |
| Xe có số khung `MC22KHUNG01` | 0 | 0 |

Kết luận: **Đạt**.

### R2. Lỗi ở giữa giao dịch, sau khi đã ghi hai bảng

Ở ca R1, lệnh lỗi là lệnh ghi đầu tiên. Ca này cho lỗi xảy ra muộn hơn, để thấy các lệnh đã ghi thành công trước đó cũng bị hủy. Chạy trực tiếp bằng `psql`, theo thứ tự hai bảng đầu của `approve_request`, rồi cố ý thêm chủ hiện hành thứ hai để gây lỗi:

```sql
BEGIN;
INSERT INTO vehicles (plate_number, chassis_number, engine_number, manufacture_year, vehicle_type_id)
VALUES ('59X9-222.22', 'MC22KHUNG01', 'MC22MAY01', 2024, 1);
INSERT INTO ownership_history (vehicle_id, owner_id, valid_from)
SELECT vehicle_id, 5, now() FROM vehicles WHERE plate_number = '59X9-222.22';
SELECT count(*) AS xe_moi_trong_giao_dich FROM vehicles WHERE plate_number = '59X9-222.22';
INSERT INTO ownership_history (vehicle_id, owner_id, valid_from)
SELECT vehicle_id, 6, now() FROM vehicles WHERE plate_number = '59X9-222.22';
COMMIT;
```

Kết quả mong đợi: lệnh `INSERT` cuối bị từ chối, `COMMIT` trở thành `ROLLBACK`, xe và dòng sở hữu vừa thêm không còn.

Kết quả thực tế:

```text
BEGIN
INSERT 0 1
INSERT 0 1
 xe_moi_trong_giao_dich
------------------------
                      1

ERROR:  conflicting key value violates exclusion constraint "ex_ownership_no_overlap"
DETAIL:  Key (vehicle_id, tstzrange(valid_from, valid_to))=(11, ["2026-12-26 08:48:02.509287+07",)) conflicts with existing key (vehicle_id, tstzrange(valid_from, valid_to))=(11, ["2026-12-26 08:48:02.509287+07",)).
ROLLBACK
```

| Dữ liệu | Trước | Trong giao dịch | Sau |
| --- | --- | --- | --- |
| Xe mới | 0 | 1 | 0 |
| Số dòng `vehicles` | 9 | không đo | 9 |
| Số dòng `ownership_history` | 10 | không đo | 10 |

Kết luận: **Đạt**.

### Duyệt lại bằng biển số hợp lệ

Sau hai lần lỗi, hồ sơ 11 vẫn dùng được. Cán bộ duyệt lại với biển số `59X9-222.22`:

```text
{"request_id":11,"status":"approved","vehicle_id":12,"plate_number":"59X9-222.22"} -> HTTP 200
```

Hồ sơ chuyển sang `approved`. Bốn bảng `vehicles`, `ownership_history`, `vehicle_status_history`, `audit_log` mỗi bảng tăng đúng một dòng (thành 10, 11, 12, 1).

Xe mới có mã 12 dù trước đó chỉ có 9 xe. Đây là hành vi bình thường: bộ đếm mã tự tăng (`IDENTITY`) không quay lui khi rollback, nên mã của hai lần lỗi bị bỏ qua.

## 3. Đồng thời: 5 yêu cầu nộp phạt cùng lúc

Câu lệnh xem trạng thái (thay mã vi phạm theo từng ca):

```sql
SELECT status, fine_amount, due_date FROM violations WHERE violation_id = 2;
SELECT count(*) AS giao_dich, count(*) FILTER (WHERE status = 'success') AS thanh_cong,
       sum(total_amount) AS tong_tien
FROM payments WHERE violation_id = 2;
```

### C1. Năm yêu cầu gửi cùng lúc

Thao tác: vi phạm 2 trong dữ liệu mẫu đang Đã thông báo, mức phạt 5.000.000 đồng, người chịu phạt là `bao.truong`. Gửi 5 yêu cầu song song:

```bash
for i in 1 2 3 4 5; do
  curl -s -w ' -> HTTP %{http_code}\n' -X POST $API/violations/2/pay \
    -H "Authorization: Bearer $OWNER" -H 'Content-Type: application/json' -d '{}' &
done; wait
```

Kết quả mong đợi: đúng một yêu cầu HTTP 200, bốn yêu cầu HTTP 409, và chỉ thêm một giao dịch.

Kết quả thực tế:

```text
{"payment_id":9,"total_amount":5177500,"status":"success","gateway_ref":"TXN2026122608480292037E","violation_status":"paid"} -> HTTP 200
{"detail":"Vi phạm đang ở trạng thái paid, không nộp phạt được"} -> HTTP 409
{"detail":"Vi phạm đang ở trạng thái paid, không nộp phạt được"} -> HTTP 409
{"detail":"Vi phạm đang ở trạng thái paid, không nộp phạt được"} -> HTTP 409
{"detail":"Vi phạm đang ở trạng thái paid, không nộp phạt được"} -> HTTP 409
```

| Dữ liệu | Trước | Sau |
| --- | --- | --- |
| Vi phạm 2: `status` | `notified` | `paid` |
| Số giao dịch của vi phạm 2 | 2 (đều thất bại, có sẵn trong `seed.sql`) | 3 |
| Số giao dịch thành công | 0 | 1 |

Số tiền 5.177.500 gồm 5.000.000 tiền phạt và 177.500 phí chậm nộp (71 ngày × 0,05% × 5.000.000).

Kết luận: **Đạt**.

### C2. Quan sát các yêu cầu chờ khóa

Ở ca C1, các yêu cầu xử lý rất nhanh nên không nhìn thấy lúc chờ. Ca này dùng một phiên `psql` (phiên A) giữ khóa hàng vi phạm trong 6 giây, rồi gửi 5 yêu cầu nộp phạt. Vi phạm 12 là vi phạm mới tạo qua API, đang Đã thông báo, mức phạt 400.000 đồng.

Phiên A:

```sql
BEGIN;
SELECT status FROM violations WHERE violation_id = 12 FOR UPDATE;
SELECT pg_sleep(6);
ROLLBACK;
```

Trong lúc phiên A giữ khóa, xem các phiên đang chờ:

```sql
SELECT count(*) AS so_phien, wait_event_type, state, left(query, 62) AS cau_lenh
FROM pg_stat_activity
WHERE datname = current_database() AND wait_event_type = 'Lock'
GROUP BY 2, 3, 4;
```

Kết quả mong đợi: cả 5 yêu cầu đứng chờ ở lệnh `SELECT ... FOR UPDATE`, chưa giao dịch nào được ghi. Khi phiên A nhả khóa, chỉ một yêu cầu thành công.

Kết quả thực tế, khi phiên A đang giữ khóa:

```text
 so_phien | wait_event_type | state  |                          cau_lenh
----------+-----------------+--------+-------------------------------------------------------------
        5 | Lock            | active | SELECT * FROM violations WHERE violation_id = $1 FOR UPDATE
```

Sau khi phiên A nhả khóa:

```text
{"payment_id":10,"total_amount":400000,"status":"success","gateway_ref":"TXN2026122608480979B82D","violation_status":"paid"} -> HTTP 200
{"detail":"Vi phạm đang ở trạng thái paid, không nộp phạt được"} -> HTTP 409
{"detail":"Vi phạm đang ở trạng thái paid, không nộp phạt được"} -> HTTP 409
{"detail":"Vi phạm đang ở trạng thái paid, không nộp phạt được"} -> HTTP 409
{"detail":"Vi phạm đang ở trạng thái paid, không nộp phạt được"} -> HTTP 409
```

| Dữ liệu | Trước | Khi đang chờ khóa | Sau |
| --- | --- | --- | --- |
| Vi phạm 12: `status` | `notified` | `notified` | `paid` |
| Số giao dịch | 0 | 0 | 1 |
| Số giao dịch thành công | 0 | 0 | 1 |

Kết luận: **Đạt**.

### Cách khóa dữ liệu

Hàm `pay_violation` (`backend/app/services/violation.py`) làm theo thứ tự:

1. `SELECT * FROM violations WHERE violation_id = ... FOR UPDATE`: khóa đúng hàng vi phạm đó. Yêu cầu đến sau phải chờ ở lệnh này.
2. Kiểm tra người chịu phạt, và trạng thái phải là `notified`.
3. `INSERT payments`, rồi `UPDATE violations SET status = 'paid'`.
4. `COMMIT`: nhả khóa.

Khi được cấp khóa, yêu cầu đến sau đọc lại bản mới nhất của hàng (đặc điểm của `FOR UPDATE` ở mức `READ COMMITTED`), thấy trạng thái đã là `paid` nên trả HTTP 409. Nếu chỉ `SELECT` thường rồi kiểm tra, cả 5 yêu cầu đều có thể đọc thấy `notified`.

Khóa theo hàng, nên yêu cầu nộp phạt cho vi phạm khác không phải chờ khóa này.

**Lớp bảo vệ trong CSDL, nếu chương trình quên khóa:**

- Trigger `trg_payments_before_insert` cũng khóa hàng vi phạm và kiểm tra trạng thái trước khi ghi giao dịch.
- Chỉ mục duy nhất bán phần `uq_payment_one_success` chỉ cho mỗi vi phạm một giao dịch `success` (ca thử UQ1 trong [`03-constraints-tests.md`](03-constraints-tests.md)).

**Hạn chế khóa chéo (deadlock):** duyệt sang tên và duyệt bồi thường mất cắp đều cần khóa nhiều bảng, nên dùng chung một thứ tự: `vehicles`, rồi `insurance_policies`, rồi `insurance_claims` hoặc `registration_requests`. Nếu PostgreSQL vẫn phát hiện deadlock, giao dịch bị hủy và API trả HTTP 409 "Xung đột đồng thời, vui lòng thử lại".

## 4. Test tự động

Chạy trong thư mục `backend/`, với `DATABASE_URL` trỏ tới CSDL thử:

```bash
pytest -v tests/integration/test_registration_transfer.py::test_duplicate_plate_rolls_back_approval tests/concurrency
```

Kết quả: 8/8 qua.

| Test | Chứng minh | Kết quả |
| --- | --- | --- |
| `test_duplicate_plate_rolls_back_approval` | Ca R1: hồ sơ không bị duyệt dở dang | PASSED |
| `test_five_parallel_payments_only_one_wins` | Ca C1: 5 yêu cầu, một thành công, đúng một giao dịch `success` | PASSED |
| `test_failed_payment_keeps_violation_payable` | Giao dịch thất bại không làm mất quyền nộp, vẫn nộp lại được | PASSED |
| `test_same_registration_approved_once` | 5 lần duyệt cùng một hồ sơ, chỉ tạo một xe | PASSED |
| `test_same_plate_for_different_requests` | 5 hồ sơ cùng xin một biển số, chỉ một được cấp | PASSED |
| `test_transfer_approved_once_single_current_owner` | 4 lần duyệt sang tên, xe vẫn chỉ có một chủ hiện hành | PASSED |
| `test_policy_paid_once` | 4 lần trả phí bảo hiểm, chỉ một giao dịch thành công | PASSED |
| `test_claim_approved_once` | 4 lần duyệt bồi thường, chỉ một lần thành công | PASSED |

Toàn bộ test của backend: 157/157 qua.
