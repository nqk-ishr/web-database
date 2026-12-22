# Hiệu năng: EXPLAIN (ANALYZE, BUFFERS) trước và sau

## 1. Môi trường và cách đo

- Hệ quản trị: PostgreSQL 17, chạy trên máy cục bộ của người đo (theo `database/README_KHOA.md`). Các VM triển khai dùng PostgreSQL 16 nhưng không dùng cho phép đo này. <!-- Khoa: kiểm tra lại phiên bản và máy đo rồi sửa nếu khác -->
- Bộ dữ liệu lớn, nạp bằng `database/generator/generate_large.sql`: 75.000 xe, 300.000 vi phạm. Trong đó 78.134 vi phạm chưa nộp (trạng thái `verified`, `notified`, khoảng 26% bảng `violations`) và 33.900 hợp đồng bảo hiểm còn hiệu lực.
- Công cụ đo: `database/scripts/run_explain.sh <before|after>`. Mỗi truy vấn chạy một lần để làm nóng bộ nhớ đệm, sau đó chạy lần thứ hai bằng `EXPLAIN (ANALYZE, BUFFERS)` và ghi lại. Đặt `statement_timeout = 60s`, `max_parallel_workers_per_gather = 0` và `jit = off` để kết quả trước và sau so sánh được với nhau.
- Mốc "trước" là schema gốc cùng view `v_vehicle_overview`, chưa có chỉ mục hiệu năng (`alembic upgrade 0004`). Mốc "sau" là sau khi tạo hai chỉ mục trong `database/indexes/perf_indexes.sql`, tức migration `0005` (`alembic upgrade head`).
- Kết quả thô: `database/report/before/`, `database/report/after/` và hai file `summary.tsv`.

## 2. Chỉ mục đã thêm

Hai chỉ mục, cùng đặt trên bảng `violations`. Nguyên nhân gốc là cột `violations.vehicle_id` không có chỉ mục nào, trong khi lịch sử vi phạm, view tổng hợp và kiểm tra nợ phạt đều tra cứu theo xe.

| Chỉ mục                 | Định nghĩa                                                                                     | Truy vấn phục vụ | Lý do                                                                                                                                                                |
| ----------------------- | ---------------------------------------------------------------------------------------------- | ---------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `ix_vio_vehicle_time`   | `(vehicle_id, occurred_at DESC)`                                                               | Q05              | Lịch sử vi phạm của một xe, mới nhất trước. Chỉ mục khớp cả điều kiện lọc lẫn thứ tự sắp xếp.                                                                        |
| `ix_vio_unpaid_vehicle` | `(vehicle_id) INCLUDE (fine_amount, due_date, status) WHERE status IN ('verified','notified')` | Q09, Q11         | Chỉ mục từng phần chỉ lập cho vi phạm chưa nộp (khoảng 26% bảng), nên nhỏ hơn nhiều. Cột `INCLUDE` cho phép quét chỉ-chỉ-mục (index-only scan), không phải đọc bảng. |

## 3. Kết quả 11 truy vấn

Số liệu lấy từ `summary.tsv`, đơn vị mili giây. "Buffers" là số trang bộ nhớ đệm (shared hit) đọc khi thực thi.

| Truy vấn                                          |                     Trước (ms) | Sau (ms) | Buffers trước | Buffers sau | Nhận xét                                                                       |
| ------------------------------------------------- | -----------------------------: | -------: | ------------: | ----------: | ------------------------------------------------------------------------------ |
| Q01 vi phạm quá hạn nộp phạt                      |                          128.2 |    158.5 |          7177 |        7177 | Không đổi (số buffers y hệt); chênh lệch thời gian là dao động giữa hai lần đo |
| Q02 chủ xe vi phạm nhiều nhất                     |                          375.0 |    328.4 |          7384 |        7384 | Không đổi                                                                      |
| Q03 tiền phạt chưa nộp theo lỗi                   |                           50.0 |     44.3 |          5897 |        5897 | Không đổi                                                                      |
| Q04 vi phạm theo camera theo tháng                |                          187.1 |    171.8 |          5935 |        5935 | Không đổi                                                                      |
| **Q05 lịch sử vi phạm của xe**                    |                       **30.7** | **0.17** |          5920 |          21 | **Nhanh hơn khoảng 100 đến 180 lần** (tùy lần đo)                              |
| Q06 lịch sử sang tên                              |                          196.5 |    154.9 |          5423 |        5423 | Không đổi                                                                      |
| Q07 hồ sơ chờ duyệt lâu nhất                      |                           0.37 |     0.30 |            72 |          72 | Không đổi                                                                      |
| Q08 bảo hiểm sắp hết hạn                          |                            3.4 |      2.3 |          1002 |        1002 | Không đổi                                                                      |
| **Q09 nợ phạt không có bảo hiểm**                 |                      **167.5** | **79.5** |          8403 |        2886 | **Nhanh hơn khoảng 1.6 đến 2 lần** (tùy lần đo), hết ghi tạm ra đĩa            |
| Q10 doanh thu và bồi thường theo công ty bảo hiểm |                           53.8 |     52.1 |          2468 |        2468 | Không đổi                                                                      |
| **Q11 báo cáo tình trạng xe (view)**              | **quá 60.000** (hết thời gian) |  **563** |      không có |     504.810 | **Từ không chạy xong thành chạy được**; xem mục 4.3                            |

Hai chỉ mục chỉ có tác dụng với ba truy vấn Q05, Q09 và Q11, vì chỉ ba truy vấn này lọc `violations` theo xe hoặc theo vi phạm chưa nộp. Các truy vấn còn lại quét toàn bảng để gộp nhóm nên chỉ mục không giúp được. Thời gian của chúng chênh nhau giữa hai lần đo là do dao động của bộ nhớ đệm, không phải do chỉ mục.

Lưu ý: ba plan chi tiết ở mục 4 được chạy lại sau lần ghi `summary.tsv`, nên số liệu lệch so với bảng trên (Q05: 0.258 ms; Q09: 101.9 ms; Q11: 825 ms). Kết luận không đổi: cả ba đều nhanh hơn rõ rệt.

## 4. Phân tích ba truy vấn được cải thiện

### 4.1 Q05, lịch sử vi phạm của một xe

```sql
SELECT x.violation_id, x.occurred_at, t.description AS loi, x.fine_amount, x.status, x.due_date
FROM violations x JOIN violation_types t ON t.violation_type_id = x.violation_type_id
WHERE x.vehicle_id = 100
ORDER BY x.occurred_at DESC
LIMIT 20 OFFSET 0;
```

Trước: quét tuần tự cả bảng 300.000 dòng chỉ để lấy 11 dòng.

```text
->  Seq Scan on violations x  (cost=0.00..9666.00 rows=5 width=33) (actual time=2.811..30.378 rows=11 loops=1)
      Filter: (vehicle_id = 100)
      Rows Removed by Filter: 299989
Buffers: shared hit=5916
Execution Time: 30.713 ms
```

Sau: dùng chỉ mục `ix_vio_vehicle_time`, chỉ đọc đúng các trang chứa 11 dòng đó.

```text
->  Bitmap Index Scan on ix_vio_vehicle_time  (cost=0.00..4.46 rows=5 width=0) (actual time=0.031..0.031 rows=11 loops=1)
      Index Cond: (vehicle_id = 100)
Buffers: shared hit=21
Execution Time: 0.258 ms
```

Số trang đọc giảm từ 5.920 xuống 21, thời gian từ 30.7 ms xuống dưới 1 ms. Đây là truy vấn của màn hình "Xe của tôi", được gọi mỗi lần chủ xe mở lịch sử vi phạm.

### 4.2 Q09, xe nợ phạt mà không có bảo hiểm hiệu lực

Trước: phải đọc 78.134 vi phạm chưa nộp qua `Bitmap Heap Scan`, gộp nhóm theo xe bằng `HashAggregate`, và bộ nhớ không đủ nên ghi tạm ra đĩa.

```text
->  Bitmap Heap Scan on violations  (cost=983.55..7865.80 rows=75811 width=13) (actual time=2.584..25.793 rows=78134 loops=1)
->  HashAggregate  (cost=12911.97..14210.50 rows=44655 width=48) (actual time=62.834..92.126 rows=46886 loops=1)
      Planned Partitions: 4  Batches: 5  Memory Usage: 8241kB  Disk Usage: 1728kB
Buffers: shared hit=8403, temp read=193 written=357
Execution Time: 167.454 ms
```

Sau: quét chỉ-chỉ-mục trên `ix_vio_unpaid_vehicle`. Dữ liệu đã sắp theo `vehicle_id` nên gộp nhóm không cần băm và không cần ghi tạm.

```text
->  Index Only Scan using ix_vio_unpaid_vehicle on violations  (cost=0.42..2864.85 rows=76596 width=13) (actual time=0.183..9.472 rows=78134 loops=1)
      Heap Fetches: 0
Buffers: shared hit=1960
Execution Time: 101.947 ms
```

`Heap Fetches: 0` cho thấy toàn bộ dữ liệu cần dùng (`fine_amount`, `due_date`, `status`) đã nằm trong chỉ mục nhờ mệnh đề `INCLUDE`. Số trang đọc giảm từ 8.403 xuống khoảng 2.000 đến 2.900 và không còn `temp read/written`. Thời gian giảm từ 167.5 ms xuống 79.5 ms (`summary.tsv`) hoặc 101.9 ms (lần chạy lại ở plan trên).

### 4.3 Q11, báo cáo tình trạng xe từ view `v_vehicle_overview`

```sql
SELECT vehicle_status, insurance_status, count(*) AS so_xe,
       sum(unpaid_amount) AS tong_no_phat, sum(overdue_count) AS so_vp_qua_han
FROM v_vehicle_overview
GROUP BY vehicle_status, insurance_status
ORDER BY vehicle_status, insurance_status;
```

View tính nợ phạt của từng xe bằng một truy vấn con `LATERAL` trên `violations`. Với 75.000 xe, truy vấn con này chạy 75.000 lần.

Trước: bị hủy do vượt `statement_timeout` 60 giây, nên không có plan thực thi. Kết quả thô chỉ có dòng `SET` (xem `database/report/before/q11_bao_cao_tinh_trang_xe_view.txt`). Có thể giải thích như sau: do không có chỉ mục theo `vehicle_id`, mỗi lần chạy truy vấn con phải quét cả bảng 300.000 dòng, tức là mất khoảng 30 ms như Q05. Nhân với 75.000 xe được khoảng 2.300 giây. Đây là ước tính từ số đo Q05, không phải số đo trực tiếp.

Sau: mỗi xe tra chỉ mục một lần, trong 75.000 vòng lặp.

```text
->  Index Only Scan using ix_vio_unpaid_vehicle on violations x  (cost=0.42..4.44 rows=1 width=13) (actual time=0.001..0.001 rows=1 loops=75000)
      Heap Fetches: 0
->  Index Scan using ex_policy_no_overlap on insurance_policies p  (cost=0.28..8.29 rows=1 width=4) (actual time=0.006..0.006 rows=1 loops=75000)
Execution Time: 825.272 ms
```

Truy vấn giờ chạy xong dưới 1 giây (563 ms ở lần đo của `summary.tsv`).

## 5. Đánh đổi của chỉ mục

- Mỗi chỉ mục làm chậm thao tác ghi trên `violations` một chút (thêm, đổi trạng thái vi phạm). Chỉ mục từng phần `ix_vio_unpaid_vehicle` giảm chi phí này vì chỉ cập nhật khi vi phạm thuộc trạng thái chưa nộp.
- Hai chỉ mục chiếm thêm dung lượng, đổi lại là các truy vấn theo xe nhanh hơn nhiều. Với màn hình của chủ xe (Q05) và báo cáo tổng hợp (Q11), việc này đáng đánh đổi.
- Chỉ mục không cải thiện các truy vấn gộp nhóm trên toàn bảng (Q01 đến Q04, Q06, Q10). Các truy vấn này chạy dưới 400 ms trên 300.000 dòng, nên chưa cần tối ưu thêm.

## 6. Cách chạy lại

```bash
# trên DB thử (generate_large.sql sẽ TRUNCATE toàn bộ bảng)
# lệnh alembic chạy trong thư mục database/ và cần đặt DATABASE_URL trước
psql -f database/schema.sql
psql -f database/seed.sql
alembic upgrade 0004                        # mốc trước: có view v_vehicle_overview, chưa có chỉ mục
psql -f database/generator/generate_large.sql

database/scripts/run_explain.sh before      # ghi database/report/before/
alembic upgrade head                        # mốc sau: tạo 2 chỉ mục (migration 0005)
database/scripts/run_explain.sh after       # ghi database/report/after/
```

## 7. Hiệu năng trang báo cáo quản trị (frontend)

**Môi trường đo:** DB `vehicle_big` (300.000 vi phạm, 75.000 xe, 60.032 người dùng, sinh bằng `generate_large.sql`), backend chạy local, frontend `npm run dev`, tài khoản `admin`, trình duyệt Chrome (DevTools).

**Thời gian phản hồi API (tab Network):**

| API                     | 18/12 (trước khi sửa frontend) | 19/12 (sau khi sửa frontend) | Dung lượng                     |
| ----------------------- | ------------------------------ | ---------------------------- | ------------------------------ |
| `/reports/violations`   | 2,04 s                         | 1,83 s                       | 4,3 kB                         |
| `/reports/unpaid-fines` | 2,07 s                         | 1,89 s                       | 6.491 kB (49.025 dòng)         |
| `/reports/insurance`    | 2,04 s                         | 1,86 s                       | 310 kB (18/12), 320 kB (19/12) |

Thời gian API chênh nhau ít giữa hai ngày là dao động giữa các lần đo, vì bản sửa chỉ nằm ở frontend và không thay đổi API.

**Vấn đề:** `ReportTable` vẽ toàn bộ dòng dữ liệu. Trang `/admin/reports` tạo ra 51.502 thẻ `<tr>` (đo bằng `document.querySelectorAll('table.report tr').length`).

**Cách xử lý (frontend):** thêm prop `limit` cho `ReportTable.jsx`, chỉ hiển thị 100 dòng đầu của hai bảng dài (xe còn phạt chưa nộp, giấy bảo hiểm sắp hết hạn), kèm ghi chú "Hiển thị 100 / N dòng đầu tiên".

**Kết quả:** số dòng `<tr>` giảm từ **51.502 xuống 302** (giảm hơn 99%).

**Quan sát khi dùng:** trước khi sửa, khi cuộn qua bảng đầu tiên trang có khựng nhẹ một nhịp (không đáng kể); sau khi sửa không còn hiện tượng này. Đây là nhận xét quan sát bằng mắt, chưa đo bằng công cụ.

**Hạn chế còn lại:** API `/reports/unpaid-fines` vẫn trả toàn bộ 49.025 dòng (6,5 MB, khoảng 2 giây). Đề xuất cải tiến: phân trang phía backend (`page`/`size`, giống các API danh sách khác) và trả thêm tổng số dòng.

![Số dòng trước khi sửa (18/12)](img/05-report-before-console-51502.png)
![Thời gian API trước khi sửa (18/12)](img/05-report-network-before.png)
![Số dòng sau khi sửa (19/12)](img/05-report-after-console-302.png)
![Thời gian API sau khi sửa (19/12)](img/05-report-network.png)