# Số dòng từng bảng

- Ngày chạy: 26/12/2026
- Phiên bản: PostgreSQL 16.16 (Debian 16.16-1.pgdg13+1), 64-bit, image Docker `postgres:16`
- Người phụ trách: Khoa. Người kiểm tra: Huế

## Lệnh đã chạy

Chạy bằng PowerShell tại thư mục gốc của repo.

```powershell
docker run -d --name evidence -e POSTGRES_PASSWORD=demo postgres:16
docker cp database evidence:/db
docker exec evidence createdb -U postgres demo
docker exec evidence createdb -U postgres large

# Bộ demo
docker exec -w /db evidence psql -U postgres -d demo -q -v ON_ERROR_STOP=1 -f schema.sql -f seed.sql -f views/v_vehicle_overview.sql

# Bộ lớn
docker exec -w /db evidence psql -U postgres -d large -q -v ON_ERROR_STOP=1 -f schema.sql -f generator/generate_large.sql -f views/v_vehicle_overview.sql -f indexes/perf_indexes.sql
```

## Câu lệnh đếm

```sql
select table_name,
       (xpath('/row/c/text()', query_to_xml(format('select count(*) as c from public.%I', table_name), false, true, '')))[1]::text::bigint as so_dong
from information_schema.tables
where table_schema = 'public' and table_type = 'BASE TABLE'
order by table_name;
```

## Kết quả

| Bảng                   |    Demo |         Lớn |
| ---------------------- | ------: | ----------: |
| cameras                |      10 |         300 |
| insurance_claims       |      10 |       1.118 |
| insurance_policies     |      11 |      56.250 |
| insurance_products     |      10 |          40 |
| insurers               |       2 |           2 |
| ownership_history      |      10 |      93.750 |
| payments               |       8 |     203.725 |
| policy_payments        |      12 |      59.625 |
| registration_requests  |      10 |      36.385 |
| roles                  |       5 |           5 |
| users                  |      17 |      60.032 |
| vehicle_status_history |      11 |      93.950 |
| vehicle_types          |      10 |          10 |
| vehicles               |       9 |      75.000 |
| violation_types        |       6 |          30 |
| violations             |      11 |     300.000 |
| **Tổng (16 bảng)**     | **152** | **980.222** |
