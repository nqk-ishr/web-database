# Migration, sao lưu và khôi phục

Môi trường thử: alembic 1.20.1, psycopg: 3.3.9, PostgreSQL 16.15, compiled by Visual C++ build 1944, 64-bit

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