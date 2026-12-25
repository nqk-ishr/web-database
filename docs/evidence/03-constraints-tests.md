# Kiểm tra ràng buộc (hợp lệ / không hợp lệ)

Tài liệu này chứng minh các ràng buộc của CSDL hoạt động đúng. Mỗi loại ràng buộc (UNIQUE bán phần, EXCLUDE, CHECK, trigger) có **một ca hợp lệ** (được chấp nhận) và **một ca bị từ chối**. Mỗi ca ghi câu lệnh, kết quả mong đợi và kết quả thực tế.

## Môi trường và cách chạy

- CSDL ở đúng trạng thái sau `alembic upgrade head` (phiên bản `0005`), nạp `schema.sql` và `seed.sql` trước khi migrate. Mã người dùng, xe, vi phạm, hợp đồng trong câu lệnh lấy từ dữ liệu mẫu `seed.sql`.
- PostgreSQL 16.16 trên Linux, Alembic 1.20.1. Câu lệnh chạy bằng `psql`.
- Mỗi ca chạy trong một giao dịch riêng và kết thúc bằng `ROLLBACK`, nên CSDL không đổi giữa các ca. Đã kiểm tra: sau cả 20 ca, số dòng của mọi bảng giống hệt một CSDL vừa dựng mới.
- Với ca bị từ chối, lệnh gây lỗi luôn đứng ngay trước `ROLLBACK`; giao dịch bị hủy sau lỗi nên `ROLLBACK` chỉ kết thúc giao dịch đó.
- Kết quả thực tế dán nguyên văn từ `psql`. Các giá trị tự sinh trong thông báo lỗi (mã số tự tăng, thời gian `now()`) sẽ khác khi chạy lại.

Dựng CSDL thử để chạy lại:

```bash
createdb vehicle_db_test
psql -v ON_ERROR_STOP=1 -d vehicle_db_test -f database/schema.sql
psql -v ON_ERROR_STOP=1 -d vehicle_db_test -f database/seed.sql
cd database && DATABASE_URL=postgresql://<user>:<mật_khẩu>@localhost:5432/vehicle_db_test alembic upgrade head
```

## Tổng hợp

| Ca | Loại | Ràng buộc | Tình huống | Kết quả thực tế | Kết luận |
| --- | --- | --- | --- | --- | --- |
| UQ1-OK | UNIQUE bán phần | `uq_payment_one_success` | Ghi giao dịch nộp phạt thành công đầu tiên cho một vi phạm | Được chấp nhận | Đạt |
| UQ1-ERR | UNIQUE bán phần | `uq_payment_one_success` | Ghi giao dịch thành công thứ hai cho cùng một vi phạm | Bị từ chối (SQLSTATE 23505) | Đạt |
| UQ2-OK | UNIQUE bán phần | `uq_policy_one_pending` | Tạo hợp đồng chờ thanh toán cho xe chưa có hợp đồng chờ | Được chấp nhận | Đạt |
| UQ2-ERR | UNIQUE bán phần | `uq_policy_one_pending` | Tạo hợp đồng chờ thanh toán thứ hai cho xe đã có một hợp đồng chờ | Bị từ chối (SQLSTATE 23505) | Đạt |
| EX1-OK | EXCLUDE | `ex_ownership_no_overlap` | Thêm khoảng sở hữu cũ nối liền ngay trước khoảng sở hữu đầu tiên của xe | Được chấp nhận | Đạt |
| EX1-ERR | EXCLUDE | `ex_ownership_no_overlap` | Thêm khoảng sở hữu chồng lên khoảng sở hữu có sẵn của cùng xe | Bị từ chối (SQLSTATE 23P01) | Đạt |
| EX2-OK | EXCLUDE | `ex_policy_no_overlap` | Kích hoạt hợp đồng gia hạn bắt đầu liền sau ngày hết hạn của hợp đồng đang hiệu lực | Được chấp nhận | Đạt |
| EX2-ERR | EXCLUDE | `ex_policy_no_overlap` | Kích hoạt hợp đồng có khoảng ngày chồng lên hợp đồng đang hiệu lực của cùng xe | Bị từ chối (SQLSTATE 23P01) | Đạt |
| CK1-OK | CHECK | `ck_users_citizen_format` | Tạo tài khoản có số căn cước đúng định dạng (12 chữ số) | Được chấp nhận | Đạt |
| CK1-ERR | CHECK | `ck_users_citizen_format` | Tạo tài khoản có số căn cước chứa chữ cái | Bị từ chối (SQLSTATE 23514) | Đạt |
| CK2-OK | CHECK | `ck_vio_notice_fields` | Chuyển vi phạm sang Đã thông báo khi có đủ số quyết định và hạn nộp | Được chấp nhận | Đạt |
| CK2-ERR | CHECK | `ck_vio_notice_fields` | Chuyển vi phạm sang Đã thông báo khi thiếu số quyết định và hạn nộp | Bị từ chối (SQLSTATE 23514) | Đạt |
| TR1-OK | Trigger | `trg_vehicles_transitions` | Đổi trạng thái xe từ Bình thường sang Báo mất | Được chấp nhận | Đạt |
| TR1-ERR | Trigger | `trg_vehicles_transitions` | Đổi trạng thái xe từ Bình thường thẳng sang Đã thu hồi | Bị từ chối (SQLSTATE 23514) | Đạt |
| TR2-OK | Trigger | `trg_payments_before_insert` | Ghi giao dịch nộp phạt cho vi phạm đã thông báo với số tiền khớp quyết định | Được chấp nhận | Đạt |
| TR2-ERR | Trigger | `trg_payments_before_insert` | Ghi giao dịch nộp phạt cho vi phạm chưa thông báo | Bị từ chối (SQLSTATE 23514) | Đạt |
| TR3-OK | Trigger | `trg_violations_checks` | Ghi vi phạm với người chịu phạt đúng là chủ xe tại thời điểm vi phạm | Được chấp nhận | Đạt |
| TR3-ERR | Trigger | `trg_violations_checks` | Ghi vi phạm với người chịu phạt không phải chủ xe tại thời điểm vi phạm | Bị từ chối (SQLSTATE 23514) | Đạt |
| TR4-OK | Trigger | `trg_users_check_insurer` | Tạo nhân viên bảo hiểm có gắn công ty bảo hiểm | Được chấp nhận | Đạt |
| TR4-ERR | Trigger | `trg_users_check_insurer` | Tạo nhân viên bảo hiểm không thuộc công ty bảo hiểm nào | Bị từ chối (SQLSTATE 23514) | Đạt |

Kết quả chung: **20/20 ca đạt**.

## 1. UNIQUE bán phần

Chỉ mục duy nhất có điều kiện `WHERE`: chỉ những dòng thỏa điều kiện mới bị ràng buộc không trùng. Lỗi trả về có SQLSTATE `23505`.

### UQ1. `uq_payment_one_success`

Luật: Mỗi vi phạm tối đa một giao dịch nộp phạt thành công.

```sql
CREATE UNIQUE INDEX uq_payment_one_success ON payments (violation_id) WHERE status = 'success';
```

#### Ca UQ1-OK (hợp lệ): Ghi giao dịch nộp phạt thành công đầu tiên cho một vi phạm

Câu lệnh:

```sql
BEGIN;
INSERT INTO payments (violation_id, paid_by, fine_amount, late_fee, status, gateway_ref)
VALUES (2, 5, 5000000, 0, 'success', 'DOC-PAY-1');
ROLLBACK;
```

Kết quả mong đợi: Được chấp nhận (`INSERT 0 1`). Vi phạm 2 đang Đã thông báo, mức phạt 5.000.000 khớp quyết định và chưa có giao dịch thành công nào.

Kết quả thực tế:

```text
BEGIN
INSERT 0 1
ROLLBACK
```

Kết luận: **Đạt**.

#### Ca UQ1-ERR (bị từ chối): Ghi giao dịch thành công thứ hai cho cùng một vi phạm

Câu lệnh:

```sql
BEGIN;
INSERT INTO payments (violation_id, paid_by, fine_amount, late_fee, status, gateway_ref)
VALUES (2, 5, 5000000, 0, 'success', 'DOC-PAY-1');
INSERT INTO payments (violation_id, paid_by, fine_amount, late_fee, status, gateway_ref)
VALUES (2, 5, 5000000, 0, 'success', 'DOC-PAY-2');
ROLLBACK;
```

Kết quả mong đợi: Lệnh `INSERT` thứ hai bị từ chối: trùng khóa duy nhất `uq_payment_one_success`.
Mã lỗi mong đợi: SQLSTATE `23505`.

Kết quả thực tế:

```text
BEGIN
INSERT 0 1
ERROR:  duplicate key value violates unique constraint "uq_payment_one_success"
DETAIL:  Key (violation_id)=(2) already exists.
ROLLBACK
```

SQLSTATE thực tế: `23505`.

Kết luận: **Đạt**.

### UQ2. `uq_policy_one_pending`

Luật: Mỗi xe tối đa một hợp đồng bảo hiểm đang chờ thanh toán.

```sql
CREATE UNIQUE INDEX uq_policy_one_pending ON insurance_policies (vehicle_id) WHERE status = 'pending_payment';
```

#### Ca UQ2-OK (hợp lệ): Tạo hợp đồng chờ thanh toán cho xe chưa có hợp đồng chờ

Câu lệnh:

```sql
BEGIN;
INSERT INTO insurance_policies (vehicle_id, product_id, buyer_id, start_date)
VALUES (4, 8, 8, '2027-06-01')
RETURNING status, start_date, end_date, premium;
ROLLBACK;
```

Kết quả mong đợi: Được chấp nhận. Xe 4 chưa có hợp đồng chờ thanh toán. Trigger tự điền ngày hết hạn (2028-05-31) và phí từ gói.

Kết quả thực tế:

```text
BEGIN
     status      | start_date |  end_date  | premium
-----------------+------------+------------+---------
 pending_payment | 2027-06-01 | 2028-05-31 |  180000
(1 row)

INSERT 0 1
ROLLBACK
```

Kết luận: **Đạt**.

#### Ca UQ2-ERR (bị từ chối): Tạo hợp đồng chờ thanh toán thứ hai cho xe đã có một hợp đồng chờ

Câu lệnh:

```sql
BEGIN;
INSERT INTO insurance_policies (vehicle_id, product_id, buyer_id, start_date)
VALUES (5, 4, 9, '2027-12-01');
ROLLBACK;
```

Kết quả mong đợi: Bị từ chối: xe 5 đã có hợp đồng 10 đang Chờ thanh toán, vi phạm `uq_policy_one_pending`.
Mã lỗi mong đợi: SQLSTATE `23505`.

Kết quả thực tế:

```text
BEGIN
ERROR:  duplicate key value violates unique constraint "uq_policy_one_pending"
DETAIL:  Key (vehicle_id)=(5) already exists.
ROLLBACK
```

SQLSTATE thực tế: `23505`.

Kết luận: **Đạt**.

## 2. EXCLUDE

Ràng buộc loại trừ: hai dòng không được đồng thời cùng xe và có khoảng thời gian chồng nhau. Lỗi trả về có SQLSTATE `23P01`.

### EX1. `ex_ownership_no_overlap`

Luật: Các khoảng sở hữu của một xe không chồng lấn nhau.

```sql
CONSTRAINT ex_ownership_no_overlap
    EXCLUDE USING gist (vehicle_id WITH =, tstzrange(valid_from, valid_to) WITH &&)  -- bảng ownership_history
```

#### Ca EX1-OK (hợp lệ): Thêm khoảng sở hữu cũ nối liền ngay trước khoảng sở hữu đầu tiên của xe

Câu lệnh:

```sql
BEGIN;
INSERT INTO ownership_history (vehicle_id, owner_id, valid_from, valid_to)
VALUES (3, 6, '2019-01-01', '2020-09-01');
ROLLBACK;
```

Kết quả mong đợi: Được chấp nhận. Khoảng 2019-01-01 đến 2020-09-01 kết thúc trước khi chủ đầu tiên của xe 3 bắt đầu sở hữu (2020-09-01 lúc 09:00 giờ Việt Nam), nên không chồng.

Kết quả thực tế:

```text
BEGIN
INSERT 0 1
ROLLBACK
```

Kết luận: **Đạt**.

#### Ca EX1-ERR (bị từ chối): Thêm khoảng sở hữu chồng lên khoảng sở hữu có sẵn của cùng xe

Câu lệnh:

```sql
BEGIN;
INSERT INTO ownership_history (vehicle_id, owner_id, valid_from, valid_to)
VALUES (3, 6, '2021-01-01', '2022-01-01');
ROLLBACK;
```

Kết quả mong đợi: Bị từ chối: khoảng 2021 đến 2022 nằm trong khoảng sở hữu từ 2020-09-01 đến 2023-02-15 của xe 3, vi phạm `ex_ownership_no_overlap`.
Mã lỗi mong đợi: SQLSTATE `23P01`.

Kết quả thực tế:

```text
BEGIN
ERROR:  conflicting key value violates exclusion constraint "ex_ownership_no_overlap"
DETAIL:  Key (vehicle_id, tstzrange(valid_from, valid_to))=(3, ["2021-01-01 00:00:00+00","2022-01-01 00:00:00+00")) conflicts with existing key (vehicle_id, tstzrange(valid_from, valid_to))=(3, ["2020-09-01 02:00:00+00","2023-02-15 02:00:00+00")).
ROLLBACK
```

SQLSTATE thực tế: `23P01`.

Kết luận: **Đạt**.

### EX2. `ex_policy_no_overlap`

Luật: Các hợp đồng đang hiệu lực của một xe không chồng khoảng ngày. Gia hạn phải bắt đầu liền sau ngày hết hạn.

```sql
CONSTRAINT ex_policy_no_overlap  -- bảng insurance_policies
    EXCLUDE USING gist (vehicle_id WITH =, daterange(start_date, end_date, '[]') WITH &&)
    WHERE (status = 'active')
```

#### Ca EX2-OK (hợp lệ): Kích hoạt hợp đồng gia hạn bắt đầu liền sau ngày hết hạn của hợp đồng đang hiệu lực

Câu lệnh:

```sql
BEGIN;
INSERT INTO insurance_policies (vehicle_id, product_id, buyer_id, start_date)
VALUES (4, 8, 8, '2027-06-01');
INSERT INTO policy_payments (policy_id, paid_by, amount, status, gateway_ref)
SELECT policy_id, 8, premium, 'success', 'DOC-POL-1'
FROM insurance_policies WHERE vehicle_id = 4 AND status = 'pending_payment';
UPDATE insurance_policies SET status = 'active'
WHERE vehicle_id = 4 AND status = 'pending_payment'
RETURNING status, start_date, end_date;
ROLLBACK;
```

Kết quả mong đợi: Được chấp nhận. Hợp đồng hiện có của xe 4 hết hạn 2027-05-31, hợp đồng mới bắt đầu 2027-06-01 nên không chồng ngày.

Kết quả thực tế:

```text
BEGIN
INSERT 0 1
INSERT 0 1
 status | start_date |  end_date
--------+------------+------------
 active | 2027-06-01 | 2028-05-31
(1 row)

UPDATE 1
ROLLBACK
```

Kết luận: **Đạt**.

#### Ca EX2-ERR (bị từ chối): Kích hoạt hợp đồng có khoảng ngày chồng lên hợp đồng đang hiệu lực của cùng xe

Câu lệnh:

```sql
BEGIN;
INSERT INTO insurance_policies (vehicle_id, product_id, buyer_id, start_date)
VALUES (4, 8, 8, '2026-12-01');
INSERT INTO policy_payments (policy_id, paid_by, amount, status, gateway_ref)
SELECT policy_id, 8, premium, 'success', 'DOC-POL-2'
FROM insurance_policies WHERE vehicle_id = 4 AND status = 'pending_payment';
UPDATE insurance_policies SET status = 'active'
WHERE vehicle_id = 4 AND status = 'pending_payment';
ROLLBACK;
```

Kết quả mong đợi: Lệnh `UPDATE` bị từ chối: hợp đồng mới bắt đầu 2026-12-01 nằm trong hiệu lực của hợp đồng hiện có (2026-06-01 đến 2027-05-31), vi phạm `ex_policy_no_overlap`.
Mã lỗi mong đợi: SQLSTATE `23P01`.

Kết quả thực tế:

```text
BEGIN
INSERT 0 1
INSERT 0 1
ERROR:  conflicting key value violates exclusion constraint "ex_policy_no_overlap"
DETAIL:  Key (vehicle_id, daterange(start_date, end_date, '[]'::text))=(4, [2026-12-01,2027-12-01)) conflicts with existing key (vehicle_id, daterange(start_date, end_date, '[]'::text))=(4, [2026-06-01,2027-06-01)).
ROLLBACK
```

SQLSTATE thực tế: `23P01`.

Kết luận: **Đạt**.

## 3. CHECK

Ràng buộc kiểm tra điều kiện ngay trên dòng dữ liệu. Lỗi trả về có SQLSTATE `23514`.

### CK1. `ck_users_citizen_format`

Luật: Số căn cước (nếu có) phải gồm 9 đến 12 chữ số.

```sql
CONSTRAINT ck_users_citizen_format  -- bảng users
    CHECK (citizen_id IS NULL OR citizen_id ~ '^[0-9]{9,12}$')
```

#### Ca CK1-OK (hợp lệ): Tạo tài khoản có số căn cước đúng định dạng (12 chữ số)

Câu lệnh:

```sql
BEGIN;
INSERT INTO users (role_id, username, password_hash, full_name, citizen_id)
VALUES ((SELECT role_id FROM roles WHERE code = 'owner'), 'doc.test', 'x', 'Nguyễn Văn Thử', '079012345678');
ROLLBACK;
```

Kết quả mong đợi: Được chấp nhận: số căn cước gồm 12 chữ số, đúng mẫu `^[0-9]{9,12}$`.

Kết quả thực tế:

```text
BEGIN
INSERT 0 1
ROLLBACK
```

Kết luận: **Đạt**.

#### Ca CK1-ERR (bị từ chối): Tạo tài khoản có số căn cước chứa chữ cái

Câu lệnh:

```sql
BEGIN;
INSERT INTO users (role_id, username, password_hash, full_name, citizen_id)
VALUES ((SELECT role_id FROM roles WHERE code = 'owner'), 'doc.test', 'x', 'Nguyễn Văn Thử', 'ABC123');
ROLLBACK;
```

Kết quả mong đợi: Bị từ chối: `ABC123` không khớp mẫu 9 đến 12 chữ số, vi phạm `ck_users_citizen_format`.
Mã lỗi mong đợi: SQLSTATE `23514`.

Kết quả thực tế:

```text
BEGIN
ERROR:  new row for relation "users" violates check constraint "ck_users_citizen_format"
DETAIL:  Failing row contains (28, 1, null, doc.test, x, Nguyễn Văn Thử, ABC123, null, null, t, 2026-12-25 03:57:37.746848+00).
ROLLBACK
```

SQLSTATE thực tế: `23514`.

Kết luận: **Đạt**.

### CK2. `ck_vio_notice_fields`

Luật: Vi phạm đã thông báo hoặc đã nộp phải có mức phạt, số quyết định và hạn nộp.

```sql
CONSTRAINT ck_vio_notice_fields  -- bảng violations
    CHECK (status NOT IN ('notified', 'paid')
           OR (fine_amount IS NOT NULL AND decision_number IS NOT NULL AND due_date IS NOT NULL))
```

#### Ca CK2-OK (hợp lệ): Chuyển vi phạm sang Đã thông báo khi có đủ số quyết định và hạn nộp

Câu lệnh:

```sql
BEGIN;
UPDATE violations
SET status = 'notified', decision_number = 'QD-DOC-01', due_date = '2027-01-15'
WHERE violation_id = 3
RETURNING violation_id, status, fine_amount, decision_number, due_date;
ROLLBACK;
```

Kết quả mong đợi: Được chấp nhận. Vi phạm 3 đang Đã xác minh, đã có mức phạt 13.000.000; thêm số quyết định và hạn nộp nên đủ điều kiện sang Đã thông báo.

Kết quả thực tế:

```text
BEGIN
 violation_id |  status  | fine_amount | decision_number |  due_date
--------------+----------+-------------+-----------------+------------
            3 | notified |    13000000 | QD-DOC-01       | 2027-01-15
(1 row)

UPDATE 1
ROLLBACK
```

Kết luận: **Đạt**.

#### Ca CK2-ERR (bị từ chối): Chuyển vi phạm sang Đã thông báo khi thiếu số quyết định và hạn nộp

Câu lệnh:

```sql
BEGIN;
UPDATE violations SET status = 'notified' WHERE violation_id = 3;
ROLLBACK;
```

Kết quả mong đợi: Bị từ chối: trạng thái Đã thông báo bắt buộc có `fine_amount`, `decision_number` và `due_date`; vi phạm 3 chưa có số quyết định và hạn nộp, vi phạm `ck_vio_notice_fields`.
Mã lỗi mong đợi: SQLSTATE `23514`.

Kết quả thực tế:

```text
BEGIN
ERROR:  new row for relation "violations" violates check constraint "ck_vio_notice_fields"
DETAIL:  Failing row contains (3, 7, 51H-789.01, 11, 3, 3, 2026-09-21 22:50:00+00, notified, 13000000, null, null, 4, 2026-09-23 02:30:00+00, null, null, 2026-12-25 03:51:41.637384+00, 2026-12-25 03:57:37.877841+00).
ROLLBACK
```

SQLSTATE thực tế: `23514`.

Kết luận: **Đạt**.

## 4. Trigger

Luật liên bảng mà `CHECK` không làm được nên viết bằng trigger. Khi vi phạm, trigger gọi `fn_rule_fail` và báo lỗi SQLSTATE `23514`.

### TR1. `trg_vehicles_transitions`

Luật: Chỉ cho các bước đổi trạng thái xe hợp lệ: bình thường sang báo mất; báo mất sang bình thường hoặc thu hồi.

#### Ca TR1-OK (hợp lệ): Đổi trạng thái xe từ Bình thường sang Báo mất

Câu lệnh:

```sql
BEGIN;
UPDATE vehicles SET status = 'stolen' WHERE vehicle_id = 1
RETURNING vehicle_id, status;
ROLLBACK;
```

Kết quả mong đợi: Được chấp nhận: bước `normal` sang `stolen` nằm trong danh sách chuyển trạng thái hợp lệ của xe.

Kết quả thực tế:

```text
BEGIN
 vehicle_id | status
------------+--------
          1 | stolen
(1 row)

UPDATE 1
ROLLBACK
```

Kết luận: **Đạt**.

#### Ca TR1-ERR (bị từ chối): Đổi trạng thái xe từ Bình thường thẳng sang Đã thu hồi

Câu lệnh:

```sql
BEGIN;
UPDATE vehicles SET status = 'revoked' WHERE vehicle_id = 1;
ROLLBACK;
```

Kết quả mong đợi: Bị từ chối bởi trigger: xe chỉ thu hồi được khi đang Báo mất, không đi thẳng từ Bình thường.
Mã lỗi mong đợi: SQLSTATE `23514`.

Kết quả thực tế:

```text
BEGIN
ERROR:  Chuyển trạng thái không hợp lệ ở bảng vehicles: normal -> revoked
CONTEXT:  PL/pgSQL function fn_rule_fail(text) line 3 at RAISE
SQL statement "SELECT fn_rule_fail(format('Chuyển trạng thái không hợp lệ ở bảng %s: %s -> %s',
                                    TG_TABLE_NAME, OLD.status, NEW.status))"
PL/pgSQL function fn_enforce_status_transitions() line 6 at PERFORM
ROLLBACK
```

SQLSTATE thực tế: `23514`.

Kết luận: **Đạt**.

### TR2. `trg_payments_before_insert`

Luật: Chỉ nộp phạt được khi vi phạm ở trạng thái Đã thông báo và số tiền khớp quyết định xử phạt.

#### Ca TR2-OK (hợp lệ): Ghi giao dịch nộp phạt cho vi phạm đã thông báo với số tiền khớp quyết định

Câu lệnh:

```sql
BEGIN;
INSERT INTO payments (violation_id, paid_by, fine_amount, late_fee, status, gateway_ref)
VALUES (11, 14, 400000, 0, 'failed', 'DOC-PAY-3');
ROLLBACK;
```

Kết quả mong đợi: Được chấp nhận. Vi phạm 11 đang Đã thông báo và mức phạt 400.000 khớp quyết định.

Kết quả thực tế:

```text
BEGIN
INSERT 0 1
ROLLBACK
```

Kết luận: **Đạt**.

#### Ca TR2-ERR (bị từ chối): Ghi giao dịch nộp phạt cho vi phạm chưa thông báo

Câu lệnh:

```sql
BEGIN;
INSERT INTO payments (violation_id, paid_by, fine_amount, late_fee, status, gateway_ref)
VALUES (4, 13, 1000000, 0, 'success', 'DOC-PAY-4');
ROLLBACK;
```

Kết quả mong đợi: Bị từ chối bởi trigger: vi phạm 4 mới ở trạng thái Mới ghi nhận, chưa thể nộp phạt.
Mã lỗi mong đợi: SQLSTATE `23514`.

Kết quả thực tế:

```text
BEGIN
ERROR:  Vi phạm không ở trạng thái Đã thông báo, không nộp phạt được
CONTEXT:  PL/pgSQL function fn_rule_fail(text) line 3 at RAISE
SQL statement "SELECT fn_rule_fail('Vi phạm không ở trạng thái Đã thông báo, không nộp phạt được')"
PL/pgSQL function fn_payments_before_insert() line 7 at PERFORM
ROLLBACK
```

SQLSTATE thực tế: `23514`.

Kết luận: **Đạt**.

### TR3. `trg_violations_checks`

Luật: Người chịu phạt phải là chủ xe tại thời điểm vi phạm.

#### Ca TR3-OK (hợp lệ): Ghi vi phạm với người chịu phạt đúng là chủ xe tại thời điểm vi phạm

Câu lệnh:

```sql
BEGIN;
INSERT INTO violations (vehicle_id, plate_number_captured, liable_owner_id, violation_type_id, camera_id, occurred_at)
VALUES (1, '59X3-123.45', 5, 5, 1, '2026-10-01 08:30:00+07');
ROLLBACK;
```

Kết quả mong đợi: Được chấp nhận: chủ xe 1 từ 2021 đến nay là người dùng 5, trùng với người chịu phạt.

Kết quả thực tế:

```text
BEGIN
INSERT 0 1
ROLLBACK
```

Kết luận: **Đạt**.

#### Ca TR3-ERR (bị từ chối): Ghi vi phạm với người chịu phạt không phải chủ xe tại thời điểm vi phạm

Câu lệnh:

```sql
BEGIN;
INSERT INTO violations (vehicle_id, plate_number_captured, liable_owner_id, violation_type_id, camera_id, occurred_at)
VALUES (1, '59X3-123.45', 6, 5, 1, '2026-10-01 08:30:00+07');
ROLLBACK;
```

Kết quả mong đợi: Bị từ chối bởi trigger: người dùng 6 không phải chủ xe 1 tại thời điểm vi phạm.
Mã lỗi mong đợi: SQLSTATE `23514`.

Kết quả thực tế:

```text
BEGIN
ERROR:  Người chịu phạt phải là chủ xe tại thời điểm vi phạm
CONTEXT:  PL/pgSQL function fn_rule_fail(text) line 3 at RAISE
SQL statement "SELECT fn_rule_fail('Người chịu phạt phải là chủ xe tại thời điểm vi phạm')"
PL/pgSQL function fn_violations_checks() line 8 at PERFORM
ROLLBACK
```

SQLSTATE thực tế: `23514`.

Kết luận: **Đạt**.

### TR4. `trg_users_check_insurer`

Luật: Nhân viên bảo hiểm bắt buộc thuộc một công ty bảo hiểm, các vai trò khác không được thuộc công ty nào.

#### Ca TR4-OK (hợp lệ): Tạo nhân viên bảo hiểm có gắn công ty bảo hiểm

Câu lệnh:

```sql
BEGIN;
INSERT INTO users (role_id, insurer_id, username, password_hash, full_name)
VALUES ((SELECT role_id FROM roles WHERE code = 'insurance_staff'), 1, 'bh.doc.test', 'x', 'Nhân viên Thử');
ROLLBACK;
```

Kết quả mong đợi: Được chấp nhận: nhân viên bảo hiểm thuộc công ty bảo hiểm 1.

Kết quả thực tế:

```text
BEGIN
INSERT 0 1
ROLLBACK
```

Kết luận: **Đạt**.

#### Ca TR4-ERR (bị từ chối): Tạo nhân viên bảo hiểm không thuộc công ty bảo hiểm nào

Câu lệnh:

```sql
BEGIN;
INSERT INTO users (role_id, username, password_hash, full_name)
VALUES ((SELECT role_id FROM roles WHERE code = 'insurance_staff'), 'bh.doc.test', 'x', 'Nhân viên Thử');
ROLLBACK;
```

Kết quả mong đợi: Bị từ chối bởi trigger: nhân viên bảo hiểm bắt buộc thuộc một công ty bảo hiểm.
Mã lỗi mong đợi: SQLSTATE `23514`.

Kết quả thực tế:

```text
BEGIN
ERROR:  Nhân viên bảo hiểm phải thuộc một công ty bảo hiểm
CONTEXT:  PL/pgSQL function fn_rule_fail(text) line 3 at RAISE
SQL statement "SELECT fn_rule_fail('Nhân viên bảo hiểm phải thuộc một công ty bảo hiểm')"
PL/pgSQL function fn_users_check_insurer() line 7 at PERFORM
ROLLBACK
```

SQLSTATE thực tế: `23514`.

Kết luận: **Đạt**.