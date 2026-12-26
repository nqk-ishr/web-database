# Sinh dữ liệu

Bộ demo nằm trong `database/seed.sql`. Bộ lớn được sinh bằng `generate_large.sql` (SQL thuần, không cần Python).

**Chú ý:** `generate_large.sql` chạy `TRUNCATE` toàn bộ bảng trước khi sinh. Chỉ chạy trên database thử.

## Cách nạp bộ lớn

Cần PostgreSQL 16. Chạy bằng PowerShell tại thư mục gốc của repo:

```powershell
docker run -d --name evidence -e POSTGRES_PASSWORD=demo postgres:16
docker cp database evidence:/db
# Chờ PostgreSQL sẵn sàng (lặp lại đến khi báo "accepting connections")
docker exec evidence pg_isready -h 127.0.0.1 -U postgres
docker exec evidence createdb -U postgres large
docker exec -w /db evidence psql -U postgres -d large -q -v ON_ERROR_STOP=1 -f schema.sql -f generator/generate_large.sql -f views/v_vehicle_overview.sql -f indexes/perf_indexes.sql
```

Đổi quy mô bằng tham số của `psql`: `-v n_owners=... -v n_vehicles=... -v n_viol=... -v n_cameras=...`
(mặc định 60000, 75000, 300000, 300).

## Số dòng

Xem [01-row-counts.md](../../docs/evidence/01-row-counts.md).
