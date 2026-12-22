# Migration, sao lưu và khôi phục

Môi trường thử T1, T2: alembic 1.20.1, psycopg: 3.3.9, PostgreSQL 16.15, compiled by Visual C++ build 1944, 64-bit

Môi trường thử T3, T4: Linux (Ubuntu 24.04), alembic 1.20.1, psycopg 3.3.10, PostgreSQL 16.16.
Dữ liệu lớn nạp bằng `database/generator/generate_large.sql` (75.000 xe, 300.000 vi phạm); CSDL đã ở `head` (0005).

## T1. CSDL trống: `alembic upgrade head`

```
INFO  [alembic.runtime.migration] Context impl PostgresqlImpl.
INFO  [alembic.runtime.migration] Will assume transactional DDL.
INFO  [alembic.runtime.migration] Running upgrade  -> 0001, Baseline: schema.sql (16 bảng, trigger, ràng buộc).
INFO  [alembic.runtime.migration] Running upgrade 0001 -> 0002, Nhật ký thao tác (audit log) của cán bộ và quản trị.
INFO  [alembic.runtime.migration] Running upgrade 0002 -> 0003, Tệp đính kèm cho hồ sơ đăng ký/sang tên và yêu cầu bồi thường (nội dung lưu trên đĩa, bảng chỉ giữ siêu dữ liệu).
INFO  [alembic.runtime.migration] Running upgrade 0003 -> 0004, View v_vehicle_overview: chủ hiện hành, bảo hiểm, vi phạm chưa nộp, hồ sơ đang xử lý.
INFO  [alembic.runtime.migration] Running upgrade 0004 -> 0005, Hai chỉ mục hiệu năng cho violations: ix_vio_vehicle_time, ix_vio_unpaid_vehicle.
```

## T2. CSDL đã có dữ liệu (luồng docker compose: nạp `schema.sql` + `seed.sql`, rồi migrate)

```
INFO  [alembic.runtime.migration] Context impl PostgresqlImpl.
INFO  [alembic.runtime.migration] Will assume transactional DDL.
INFO  [alembic.runtime.migration] Running upgrade  -> 0001, Baseline: schema.sql (16 bảng, trigger, ràng buộc).
INFO  [alembic.runtime.migration] Running upgrade 0001 -> 0002, Nhật ký thao tác (audit log) của cán bộ và quản trị.
INFO  [alembic.runtime.migration] Running upgrade 0002 -> 0003, Tệp đính kèm cho hồ sơ đăng ký/sang tên và yêu cầu bồi thường (nội dung lưu trên đĩa, bảng chỉ giữ siêu dữ liệu).
INFO  [alembic.runtime.migration] Running upgrade 0003 -> 0004, View v_vehicle_overview: chủ hiện hành, bảo hiểm, vi phạm chưa nộp, hồ sơ đang xử lý.
INFO  [alembic.runtime.migration] Running upgrade 0004 -> 0005, Hai chỉ mục hiệu năng cho violations: ix_vio_vehicle_time, ix_vio_unpaid_vehicle.
```

## T3. Lùi rồi tiến lại trên dữ liệu lớn

Các lệnh: `alembic downgrade -1`, `alembic downgrade 0003`, `alembic upgrade head`. Sau mỗi lệnh kiểm tra phiên bản, view, hai chỉ mục và số dòng.

```text
--- trước khi lùi
alembic_version=0005
view v_vehicle_overview: co
ix_vio_vehicle_time: co
ix_vio_unpaid_vehicle: co
vehicles=75000 violations=300000

--- alembic downgrade -1
INFO  [alembic.runtime.migration] Running downgrade 0005 -> 0004, Hai chỉ mục hiệu năng cho violations: ix_vio_vehicle_time, ix_vio_unpaid_vehicle.
alembic_version=0004
view v_vehicle_overview: co
ix_vio_vehicle_time: khong co
ix_vio_unpaid_vehicle: khong co
vehicles=75000 violations=300000

--- alembic downgrade 0003
INFO  [alembic.runtime.migration] Running downgrade 0004 -> 0003, View v_vehicle_overview: chủ hiện hành, bảo hiểm, vi phạm chưa nộp, hồ sơ đang xử lý.
alembic_version=0003
view v_vehicle_overview: khong co
ix_vio_vehicle_time: khong co
ix_vio_unpaid_vehicle: khong co
vehicles=75000 violations=300000

--- alembic upgrade head
INFO  [alembic.runtime.migration] Running upgrade 0003 -> 0004, View v_vehicle_overview: chủ hiện hành, bảo hiểm, vi phạm chưa nộp, hồ sơ đang xử lý.
INFO  [alembic.runtime.migration] Running upgrade 0004 -> 0005, Hai chỉ mục hiệu năng cho violations: ix_vio_vehicle_time, ix_vio_unpaid_vehicle.
alembic_version=0005
view v_vehicle_overview: co
ix_vio_vehicle_time: co
ix_vio_unpaid_vehicle: co
vehicles=75000 violations=300000
```

Mỗi bước lùi chỉ bỏ đúng đối tượng của revision đó (0005 bỏ hai chỉ mục, 0004 bỏ view). Dữ liệu giữ nguyên 75.000 xe và 300.000 vi phạm. `upgrade head` tạo lại đủ cả hai.

## T4. Sao lưu, khôi phục và kiểm tra

Các lệnh (trong thư mục `database/`): `scripts/backup_restore.sh backup`, `scripts/backup_restore.sh restore <file .dump>`, `scripts/backup_restore.sh verify`. Dữ liệu là bộ lớn ở T3 (đã ở `head`).

```text
OK: ../backup/vehicle_db_20261222_024955.dump (30M)
OK: khoi phuc vao vehicle_db_restored
roles                            5         5  OK
insurers                         2         2  OK
users                        60032     60032  OK
vehicle_types                   10        10  OK
violation_types                 30        30  OK
cameras                        300       300  OK
vehicles                     75000     75000  OK
ownership_history            93750     93750  OK
registration_requests        36385     36385  OK
violations                  300000    300000  OK
payments                    203725    203725  OK
insurance_products              40        40  OK
insurance_policies           56250     56250  OK
policy_payments              59625     59625  OK
insurance_claims              1118      1118  OK
vehicle_status_history       93950     93950  OK
alembic_version                  1         1  OK
checksum violations  OK
checksum payments  OK
checksum view  OK
chi muc: 74 / 74   rang buoc: 109 / 109   trigger: 18 / 18
=> KHOI PHUC DUNG
```

Số dòng của 16 bảng và bảng `alembic_version` khớp giữa CSDL gốc và CSDL khôi phục. Ba checksum (`violations`, `payments`, view `v_vehicle_overview`) khớp. Số chỉ mục (74), ràng buộc (109) và trigger (18) khớp.