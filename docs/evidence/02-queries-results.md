# Truy vấn và kết quả

- Phiên bản: PostgreSQL 16.16, image Docker `postgres:16`
- Dữ liệu: bộ lớn (database `large`, sinh bằng `generate_large.sql`), đã tạo view `v_vehicle_overview` và chỉ mục `perf_indexes.sql`
- Múi giờ phiên chạy: Asia/Ho_Chi_Minh
- Lệnh chạy mỗi truy vấn: `psql -U postgres -d large -X -v ON_ERROR_STOP=1 -f <file.sql>`
- Ngày chạy: 26/12/2026 14:37

## Q01

**Mục đích:** Liệt kê 50 vi phạm quá hạn nộp phạt lâu nhất và ước tính tiền phạt trễ.

File: `database/queries/q01_vi_pham_qua_han_nop_phat.sql`

```sql
-- Q01: Vi pham qua han nop phat (suy ra tu due_date) + phat tre uoc tinh 0,05%/ngay
SELECT x.violation_id, x.decision_number, u.full_name AS chu_xe, x.fine_amount, x.due_date,
       (now() AT TIME ZONE 'Asia/Ho_Chi_Minh')::date - x.due_date AS so_ngay_qua_han,
       round(x.fine_amount * 0.0005 * ((now() AT TIME ZONE 'Asia/Ho_Chi_Minh')::date - x.due_date)) AS phat_tre_uoc_tinh
FROM violations x
JOIN users u ON u.user_id = x.liable_owner_id
WHERE x.status = 'notified' AND x.due_date < (now() AT TIME ZONE 'Asia/Ho_Chi_Minh')::date
ORDER BY so_ngay_qua_han DESC, x.violation_id
LIMIT 50;

```

**Kết quả:**

```text
 violation_id | decision_number |           chu_xe           | fine_amount |  due_date  | so_ngay_qua_han | phat_tre_uoc_tinh 
--------------+-----------------+----------------------------+-------------+------------+-----------------+-------------------
           20 | QD-00091026     | Vũ Thị Phúc                |      230000 | 2025-01-27 |             698 |             80270
           33 | QD-00007792     | Đỗ Thu Dũng                |      600000 | 2025-01-27 |             698 |            209400
           77 | QD-00207806     | Nguyễn Văn Dũng            |     1130000 | 2025-01-27 |             698 |            394370
          110 | QD-00133384     | Phạm Xuân Cường            |    18990000 | 2025-01-27 |             698 |           6627510
           13 | QD-00147609     | Đặng Minh Bình             |      450000 | 2025-01-28 |             697 |            156825
           16 | QD-00190624     | Công ty TNHH Vận tải 12936 |      980000 | 2025-01-28 |             697 |            341530
           21 | QD-00005035     | Trần Thị Phúc              |      830000 | 2025-01-28 |             697 |            289255
           42 | QD-00264158     | Nguyễn Quang Trang         |    18590000 | 2025-01-28 |             697 |           6478615
           43 | QD-00207590     | Đỗ Xuân An                 |      730000 | 2025-01-28 |             697 |            254405
           75 | QD-00088746     | Đỗ Xuân Khoa               |     1110000 | 2025-01-28 |             697 |            386835
           76 | QD-00200675     | Vũ Thu Huế                 |     2040000 | 2025-01-28 |             697 |            710940
           99 | QD-00121841     | Nguyễn Thu Khoa            |     1320000 | 2025-01-28 |             697 |            460020
          102 | QD-00185272     | Phạm Xuân Cường            |      800000 | 2025-01-28 |             697 |            278800
          119 | QD-00277046     | Công ty TNHH Vận tải 2277  |    18890000 | 2025-01-28 |             697 |           6583165
          129 | QD-00092605     | Hoàng Xuân Lan             |      400000 | 2025-01-28 |             697 |            139400
          141 | QD-00011259     | Lê Minh Phúc               |      710000 | 2025-01-28 |             697 |            247435
          145 | QD-00052227     | Trần Thị Bình              |      470000 | 2025-01-28 |             697 |            163795
          156 | QD-00196392     | Lê Quang Khánh             |      530000 | 2025-01-28 |             697 |            184705
          157 | QD-00021853     | Bùi Quang Nam              |      800000 | 2025-01-28 |             697 |            278800
          158 | QD-00197356     | Phan Thị Huế               |      600000 | 2025-01-28 |             697 |            209100
          182 | QD-00290305     | Trần Thu Hải               |     2220000 | 2025-01-28 |             697 |            773670
          188 | QD-00190513     | Đặng Xuân Khánh            |     1170000 | 2025-01-28 |             697 |            407745
          192 | QD-00212913     | Bùi Thị Cường              |     1000000 | 2025-01-28 |             697 |            348500
          194 | QD-00167919     | Đỗ Quang Khoa              |      470000 | 2025-01-28 |             697 |            163795
          199 | QD-00096514     | Đỗ Xuân Phúc               |      600000 | 2025-01-28 |             697 |            209100
          204 | QD-00155864     | Lê Xuân Nam                |      550000 | 2025-01-28 |             697 |            191675
          207 | QD-00015607     | Bùi Văn Nam                |      540000 | 2025-01-28 |             697 |            188190
          215 | QD-00202908     | Trần Quang Bình            |      470000 | 2025-01-28 |             697 |            163795
          228 | QD-00285655     | Đặng Văn Bình              |      420000 | 2025-01-28 |             697 |            146370
          230 | QD-00076674     | Phạm Minh Hải              |      540000 | 2025-01-28 |             697 |            188190
          244 | QD-00061866     | Vũ Minh Cường              |      200000 | 2025-01-28 |             697 |             69700
          274 | QD-00105293     | Lê Quang Khánh             |      520000 | 2025-01-28 |             697 |            181220
          276 | QD-00272452     | Bùi Quang An               |     4880000 | 2025-01-28 |             697 |           1700680
          287 | QD-00286683     | Đặng Thu Khoa              |     2190000 | 2025-01-28 |             697 |            763215
          295 | QD-00148036     | Đỗ Xuân Bình               |      300000 | 2025-01-28 |             697 |            104550
          298 | QD-00202011     | Đặng Quang Cường           |     1190000 | 2025-01-28 |             697 |            414715
          299 | QD-00180412     | Hoàng Quang Bình           |     1120000 | 2025-01-28 |             697 |            390320
          326 | QD-00033436     | Vũ Quang An                |      800000 | 2025-01-28 |             697 |            278800
          327 | QD-00180517     | Hoàng Quang An             |      290000 | 2025-01-28 |             697 |            101065
          352 | QD-00085515     | Vũ Quang Huế               |     1000000 | 2025-01-28 |             697 |            348500
          433 | QD-00068551     | Đặng Thị Khoa              |      800000 | 2025-01-28 |             697 |            278800
          509 | QD-00270114     | Đỗ Văn Hải                 |    12770000 | 2025-01-28 |             697 |           4450345
           10 | QD-00254072     | Bùi Quang Hải              |    18760000 | 2025-01-29 |             696 |           6528480
           11 | QD-00205816     | Bùi Xuân Khánh             |      920000 | 2025-01-29 |             696 |            320160
           24 | QD-00062451     | Vũ Thị Khoa                |     1130000 | 2025-01-29 |             696 |            393240
           35 | QD-00071872     | Phạm Minh Cường            |      200000 | 2025-01-29 |             696 |             69600
           40 | QD-00129998     | Phạm Thu Khánh             |      950000 | 2025-01-29 |             696 |            330600
           79 | QD-00184619     | Nguyễn Xuân Khoa           |      330000 | 2025-01-29 |             696 |            114840
           82 | QD-00110686     | Nguyễn Thu Khoa            |     2540000 | 2025-01-29 |             696 |            883920
           94 | QD-00148692     | Đặng Văn Bình              |    18560000 | 2025-01-29 |             696 |           6458880
(50 rows)

```

## Q02

**Mục đích:** Xếp hạng chủ xe có nhiều vi phạm nhất, tính theo chủ xe tại thời điểm vi phạm.

File: `database/queries/q02_chu_xe_vi_pham_nhieu_nhat.sql`

```sql
-- Q02: Chu xe vi pham nhieu nhat - tinh theo chu xe TAI THOI DIEM vi pham (RANK)
SELECT * FROM (
  SELECT u.user_id, u.full_name, count(*) AS so_vi_pham, COALESCE(sum(x.fine_amount), 0) AS tong_tien_phat,
         RANK() OVER (ORDER BY count(*) DESC) AS hang
  FROM violations x
  JOIN users u ON u.user_id = x.liable_owner_id
  WHERE x.status <> 'cancelled'
  GROUP BY u.user_id, u.full_name
) t WHERE hang <= 10
ORDER BY hang, user_id;

```

**Kết quả:**

```text
 user_id |        full_name        | so_vi_pham | tong_tien_phat | hang 
---------+-------------------------+------------+----------------+------
     202 | Nguyễn Minh An          |         77 |      224900000 |    1
      46 | Hoàng Thị Cường         |         75 |      159380000 |    2
      59 | Đặng Quang Dũng         |         62 |      175760000 |    3
      98 | Công ty TNHH Vận tải 66 |         53 |      195820000 |    4
     176 | Hoàng Quang Lan         |         49 |       71950000 |    5
     111 | Đỗ Thị Trang            |         47 |       89700000 |    6
     163 | Trần Thị Khánh          |         44 |       98190000 |    7
     150 | Bùi Minh Hải            |         42 |      139730000 |    8
    2386 | Hoàng Thị An            |         41 |       63150000 |    9
     124 | Lê Thu Bình             |         40 |       98500000 |   10
(10 rows)

```

## Q03

**Mục đích:** Tổng tiền phạt chưa nộp theo từng loại lỗi và tỷ trọng của mỗi lỗi.

File: `database/queries/q03_tien_phat_chua_nop_theo_loi.sql`

```sql
-- Q03: Tien phat chua nop theo loai loi, ty trong (SUM() OVER)
SELECT t.code, t.description, count(*) AS so_vi_pham, sum(x.fine_amount) AS tien_chua_nop,
       round(100.0 * sum(x.fine_amount) / sum(sum(x.fine_amount)) OVER (), 2) AS ty_trong_pct
FROM violations x JOIN violation_types t ON t.violation_type_id = x.violation_type_id
WHERE x.status = 'notified'
GROUP BY t.violation_type_id, t.code, t.description
ORDER BY tien_chua_nop DESC;

```

**Kết quả:**

```text
          code           |                            description                             | so_vi_pham | tien_chua_nop | ty_trong_pct 
-------------------------+--------------------------------------------------------------------+------------+---------------+--------------
 RED_LIGHT_CAR           | Ô tô vượt đèn đỏ: không chấp hành tín hiệu đèn giao thông          |       5010 |   95177520000 |        47.12
 SPEED_OVER_20           | Ô tô quá tốc độ trên 20 đến 35 km/h                                |       3166 |   41128590000 |        20.36
 RED_LIGHT_MOTO          | Xe máy, mô tô vượt đèn đỏ: không chấp hành tín hiệu đèn giao thông |       3621 |   18116460000 |         8.97
 RESERVED_LANE           | Đi vào làn đường dành riêng                                        |       3009 |    7537900000 |         3.73
 VT009                   | Lỗi vi phạm giao thông số 9                                        |       2373 |    2608440000 |         1.29
 VT019                   | Lỗi vi phạm giao thông số 19                                       |       1995 |    2590020000 |         1.28
 VT014                   | Lỗi vi phạm giao thông số 14                                       |       2154 |    2589290000 |         1.28
 VT007                   | Lỗi vi phạm giao thông số 7                                        |       2596 |    2353520000 |         1.17
 VT023                   | Lỗi vi phạm giao thông số 23                                       |       1896 |    2087010000 |         1.03
 VT029                   | Lỗi vi phạm giao thông số 29                                       |       1869 |    2058830000 |         1.02
 VT018                   | Lỗi vi phạm giao thông số 18                                       |       2018 |    2011370000 |         1.00
 VT008                   | Lỗi vi phạm giao thông số 8                                        |       2491 |    1992800000 |         0.99
 VT013                   | Lỗi vi phạm giao thông số 13                                       |       2204 |    1986870000 |         0.98
 VT024                   | Lỗi vi phạm giao thông số 24                                       |       1871 |    1871000000 |         0.93
 VT027                   | Lỗi vi phạm giao thông số 27                                       |       1869 |    1665700000 |         0.82
 VT011                   | Lỗi vi phạm giao thông số 11                                       |       2258 |    1572940000 |         0.78
 VT022                   | Lỗi vi phạm giao thông số 22                                       |       1943 |    1547220000 |         0.77
 VT028                   | Lỗi vi phạm giao thông số 28                                       |       1755 |    1404000000 |         0.70
 VT017                   | Lỗi vi phạm giao thông số 17                                       |       1988 |    1391590000 |         0.69
 STOP_LINE               | Dừng xe quá vạch dừng                                              |       2779 |    1384000000 |         0.69
 VT012                   | Lỗi vi phạm giao thông số 12                                       |       2201 |    1320600000 |         0.65
 VT026                   | Lỗi vi phạm giao thông số 26                                       |       1915 |    1158890000 |         0.57
 NO_COMPULSORY_INSURANCE | Không có bảo hiểm bắt buộc còn hiệu lực                            |       2691 |    1081230000 |         0.54
 VT015                   | Lỗi vi phạm giao thông số 15                                       |       2144 |    1059670000 |         0.52
 VT021                   | Lỗi vi phạm giao thông số 21                                       |       1899 |     948950000 |         0.47
 VT010                   | Lỗi vi phạm giao thông số 10                                       |       2245 |     910020000 |         0.45
 VT016                   | Lỗi vi phạm giao thông số 16                                       |       2040 |     816000000 |         0.40
 VT030                   | Lỗi vi phạm giao thông số 30                                       |       1689 |     664830000 |         0.33
 VT025                   | Lỗi vi phạm giao thông số 25                                       |       1853 |     554570000 |         0.27
 VT020                   | Lỗi vi phạm giao thông số 20                                       |       1941 |     388200000 |         0.19
(30 rows)

```

## Q04

**Mục đích:** Ba camera ghi nhận nhiều vi phạm nhất mỗi tháng trong 12 tháng gần đây.

File: `database/queries/q04_vi_pham_theo_camera_thang.sql`

```sql
-- Q04: Top 3 camera co nhieu vi pham nhat moi thang trong 12 thang gan nhat (CTE + ROW_NUMBER)
WITH m AS (
  SELECT c.code, c.location_name, date_trunc('month', x.occurred_at)::date AS thang,
         count(*) AS so_vi_pham, COALESCE(sum(x.fine_amount), 0) AS tong_phat
  FROM violations x JOIN cameras c ON c.camera_id = x.camera_id
  WHERE x.occurred_at >= date_trunc('month', now()) - interval '11 months'
  GROUP BY c.camera_id, c.code, c.location_name, date_trunc('month', x.occurred_at)
)
SELECT * FROM (SELECT m.*, ROW_NUMBER() OVER (PARTITION BY thang ORDER BY so_vi_pham DESC, code) AS rn FROM m) s
WHERE rn <= 3 ORDER BY thang, rn;

```

**Kết quả:**

```text
    code    |                   location_name                    |   thang    | so_vi_pham | tong_phat | rn 
------------+----------------------------------------------------+------------+------------+-----------+----
 CAM-SG-036 | Ngã tư An Sương, Trần Hưng Đạo, Tân Bình           | 2026-01-01 |         64 | 131010000 |  1
 CAM-SG-255 | Cầu Phú Mỹ, Nguyễn Văn Linh, Gò Vấp                | 2026-01-01 |         61 |  97240000 |  2
 CAM-SG-198 | Ngã ba Cát Lái, Võ Văn Ngân, Quận 12               | 2026-01-01 |         60 | 132690000 |  3
 CAM-SG-023 | Ngã sáu Phù Đổng, Xa lộ Hà Nội, Gò Vấp             | 2026-02-01 |         53 | 209110000 |  1
 CAM-SG-013 | Ngã sáu Phù Đổng, Võ Văn Tần, Quận 7               | 2026-02-01 |         52 |  99080000 |  2
 CAM-SG-031 | Vòng xoay Dân Chủ, Trần Hưng Đạo, Gò Vấp           | 2026-02-01 |         52 |  82140000 |  3
 CAM-SG-024 | Ngã tư Bảy Hiền, Xa lộ Hà Nội, Bình Thạnh          | 2026-03-01 |         66 | 223490000 |  1
 CAM-SG-013 | Ngã sáu Phù Đổng, Võ Văn Tần, Quận 7               | 2026-03-01 |         64 | 137620000 |  2
 CAM-SG-236 | Ngã tư An Sương, Trần Hưng Đạo, Tân Bình           | 2026-03-01 |         63 | 193780000 |  3
 CAM-SG-173 | Ngã sáu Phù Đổng, Mai Chí Thọ, Quận 7              | 2026-04-01 |         62 | 243410000 |  1
 CAM-SG-191 | Vòng xoay Dân Chủ, Võ Văn Ngân, Gò Vấp             | 2026-04-01 |         62 | 210260000 |  2
 CAM-SG-121 | Vòng xoay Dân Chủ, Xa lộ Hà Nội, Quận 3            | 2026-04-01 |         61 | 154090000 |  3
 CAM-SG-244 | Ngã tư Bảy Hiền, Cách Mạng Tháng Tám, Tân Bình     | 2026-05-01 |         59 | 218530000 |  1
 CAM-SG-274 | Ngã tư Bảy Hiền, Mai Chí Thọ, Thành phố Thủ Đức    | 2026-05-01 |         59 | 116720000 |  2
 CAM-SG-219 | Ngã tư Thủ Đức, Võ Văn Tần, Quận 1                 | 2026-05-01 |         58 | 127390000 |  3
 CAM-SG-032 | Cầu Sài Gòn, Trần Hưng Đạo, Bình Thạnh             | 2026-06-01 |         57 | 126930000 |  1
 CAM-SG-255 | Cầu Phú Mỹ, Nguyễn Văn Linh, Gò Vấp                | 2026-06-01 |         57 | 110970000 |  2
 CAM-SG-258 | Ngã ba Cát Lái, Nguyễn Văn Linh, Thành phố Thủ Đức | 2026-06-01 |         57 | 165780000 |  3
 CAM-SG-162 | Cầu Sài Gòn, Quốc lộ 22, Thành phố Thủ Đức         | 2026-07-01 |         67 | 123010000 |  1
 CAM-SG-285 | Cầu Phú Mỹ, Đồng Văn Cống, Quận 7                  | 2026-07-01 |         63 | 219410000 |  2
 CAM-SG-011 | Vòng xoay Dân Chủ, Võ Văn Tần, Quận 1              | 2026-07-01 |         62 | 290360000 |  3
 CAM-SG-001 | Vòng xoay Dân Chủ, Điện Biên Phủ, Quận 3           | 2026-08-01 |         63 | 112810000 |  1
 CAM-SG-119 | Ngã tư Thủ Đức, Võ Văn Tần, Gò Vấp                 | 2026-08-01 |         61 | 124240000 |  2
 CAM-SG-296 | Ngã tư An Sương, Võ Văn Ngân, Bình Thạnh           | 2026-08-01 |         60 | 222840000 |  3
 CAM-SG-220 | Ngã tư Hàng Xanh, Xa lộ Hà Nội, Tân Bình           | 2026-09-01 |         59 | 138190000 |  1
 CAM-SG-123 | Ngã sáu Phù Đổng, Xa lộ Hà Nội, Quận 1             | 2026-09-01 |         56 | 183450000 |  2
 CAM-SG-047 | Nút giao Mỹ Thủy, Cách Mạng Tháng Tám, Gò Vấp      | 2026-09-01 |         54 | 112750000 |  3
 CAM-SG-076 | Ngã tư An Sương, Mai Chí Thọ, Tân Bình             | 2026-10-01 |         64 | 167770000 |  1
 CAM-SG-244 | Ngã tư Bảy Hiền, Cách Mạng Tháng Tám, Tân Bình     | 2026-10-01 |         64 | 129490000 |  2
 CAM-SG-208 | Ngã ba Cát Lái, Điện Biên Phủ, Bình Thạnh          | 2026-10-01 |         59 | 120000000 |  3
 CAM-SG-142 | Cầu Sài Gòn, Cách Mạng Tháng Tám, Quận 12          | 2026-11-01 |         60 | 149630000 |  1
 CAM-SG-043 | Ngã sáu Phù Đổng, Cách Mạng Tháng Tám, Quận 1      | 2026-11-01 |         57 | 199480000 |  2
 CAM-SG-049 | Ngã tư Thủ Đức, Cách Mạng Tháng Tám, Quận 3        | 2026-11-01 |         57 |  99420000 |  3
 CAM-SG-007 | Nút giao Mỹ Thủy, Điện Biên Phủ, Gò Vấp            | 2026-12-01 |         52 | 120110000 |  1
 CAM-SG-249 | Ngã tư Thủ Đức, Cách Mạng Tháng Tám, Quận 3        | 2026-12-01 |         52 | 127270000 |  2
 CAM-SG-143 | Ngã sáu Phù Đổng, Cách Mạng Tháng Tám, Gò Vấp      | 2026-12-01 |         51 |  58260000 |  3
(36 rows)

```

## Q05

**Mục đích:** Lịch sử vi phạm của một xe (vehicle_id = 100), có phân trang.

File: `database/queries/q05_lich_su_vi_pham_cua_xe.sql`

```sql
-- Q05: Lich su vi pham cua mot xe, phan trang (man hinh "Xe cua toi")
SELECT x.violation_id, x.occurred_at, t.description AS loi, x.fine_amount, x.status, x.due_date
FROM violations x JOIN violation_types t ON t.violation_type_id = x.violation_type_id
WHERE x.vehicle_id = 100
ORDER BY x.occurred_at DESC
LIMIT 20 OFFSET 0;

```

**Kết quả:**

```text
 violation_id |          occurred_at          |                            loi                            | fine_amount |  status   |  due_date  
--------------+-------------------------------+-----------------------------------------------------------+-------------+-----------+------------
       262999 | 2026-10-10 10:36:14.814378+07 | Lỗi vi phạm giao thông số 11                              |      640000 | paid      | 2026-11-13
       246010 | 2026-08-28 21:20:22.557178+07 | Lỗi vi phạm giao thông số 15                              |      330000 | notified  | 2026-10-02
       224814 | 2026-07-07 11:16:21.770956+07 | Ô tô vượt đèn đỏ: không chấp hành tín hiệu đèn giao thông |             | cancelled | 
       201774 | 2026-05-10 14:05:05.573651+07 | Lỗi vi phạm giao thông số 25                              |             | cancelled | 
       164017 | 2026-02-06 11:08:17.549826+07 | Ô tô vượt đèn đỏ: không chấp hành tín hiệu đèn giao thông |    19500000 | paid      | 2026-03-11
       152944 | 2026-01-10 00:47:38.528201+07 | Lỗi vi phạm giao thông số 29                              |     1150000 | paid      | 2026-02-13
       101966 | 2025-09-05 07:05:44.690422+07 | Lỗi vi phạm giao thông số 7                               |     1100000 | paid      | 2025-10-08
        84572 | 2025-07-23 21:28:50.251998+07 | Lỗi vi phạm giao thông số 16                              |      400000 | notified  | 2025-08-27
        60530 | 2025-05-25 07:08:45.486865+07 | Ô tô vượt đèn đỏ: không chấp hành tín hiệu đèn giao thông |    18080000 | notified  | 2025-06-27
        26683 | 2025-03-02 17:29:24.825643+07 | Lỗi vi phạm giao thông số 21                              |      490000 | notified  | 2025-04-05
        25172 | 2025-02-26 23:47:12.226487+07 | Ô tô vượt đèn đỏ: không chấp hành tín hiệu đèn giao thông |    18690000 | paid      | 2025-04-01
(11 rows)

```

## Q06

**Mục đích:** 50 lần sang tên gần nhất, gồm chủ cũ và chủ mới.

File: `database/queries/q06_lich_su_sang_ten.sql`

```sql
-- Q06: Cac lan sang ten gan nhat: chu cu -> chu moi (LAG OVER, JOIN 4 bang)
WITH h AS (
  SELECT oh.vehicle_id, oh.owner_id, oh.valid_from,
         LAG(oh.owner_id) OVER (PARTITION BY oh.vehicle_id ORDER BY oh.valid_from) AS prev_owner
  FROM ownership_history oh
)
SELECT v.plate_number, pu.full_name AS chu_cu, nu.full_name AS chu_moi, h.valid_from AS ngay_sang_ten
FROM h
JOIN vehicles v ON v.vehicle_id = h.vehicle_id
JOIN users nu   ON nu.user_id = h.owner_id
JOIN users pu   ON pu.user_id = h.prev_owner
WHERE h.prev_owner IS NOT NULL
ORDER BY h.valid_from DESC
LIMIT 50;

```

**Kết quả:**

```text
 plate_number |           chu_cu           |          chu_moi           |         ngay_sang_ten         
--------------+----------------------------+----------------------------+-------------------------------
 10A-00350    | Trần Xuân Khoa             | Lê Xuân Khoa               | 2026-12-16 14:29:46.611952+07
 70A-00428    | Trần Xuân Hải              | Công ty TNHH Vận tải 26202 | 2026-12-16 14:29:46.611952+07
 70A-00288    | Trần Văn Khoa              | Lê Xuân Nam                | 2026-12-16 14:29:46.611952+07
 30A-00341    | Trần Văn Khoa              | Lê Văn Cường               | 2026-12-16 14:29:46.611952+07
 50A-00402    | Trần Xuân Khoa             | Lê Văn An                  | 2026-12-16 14:29:46.611952+07
 10A-00420    | Trần Văn An                | Lê Văn Cường               | 2026-12-16 14:29:46.611952+07
 10A-00245    | Trần Xuân Cường            | Lê Xuân Hải                | 2026-12-16 14:29:46.611952+07
 10A-00280    | Trần Quang Khánh           | Lê Văn Dũng                | 2026-12-16 14:29:46.611952+07
 10A-00315    | Trần Văn Khoa              | Lê Quang Trang             | 2026-12-16 14:29:46.611952+07
 50A-00332    | Trần Quang Dũng            | Lê Quang Hải               | 2026-12-16 14:29:46.611952+07
 30A-00376    | Trần Xuân Khoa             | Lê Quang Phúc              | 2026-12-16 14:29:46.611952+07
 70A-00393    | Trần Văn Dũng              | Lê Quang Dũng              | 2026-12-16 14:29:46.611952+07
 30A-00201    | Trần Quang Nam             | Lê Văn An                  | 2026-12-16 14:29:46.611952+07
 30A-00411    | Trần Quang Lan             | Lê Quang Hải               | 2026-12-16 14:29:46.611952+07
 50A-00227    | Trần Quang Nam             | Lê Xuân Cường              | 2026-12-16 14:29:46.611952+07
 30A-00236    | Trần Văn Phúc              | Lê Văn Khoa                | 2026-12-16 14:29:46.611952+07
 70A-00253    | Trần Quang Khánh           | Lê Quang Bình              | 2026-12-16 14:29:46.611952+07
 30A-00271    | Trần Xuân Cường            | Lê Quang Khánh             | 2026-12-16 14:29:46.611952+07
 50A-00297    | Trần Xuân Trang            | Lê Văn Huế                 | 2026-12-16 14:29:46.611952+07
 30A-00306    | Trần Quang Dũng            | Lê Xuân Cường              | 2026-12-16 14:29:46.611952+07
 10A-00175    | Trần Quang Nam             | Lê Quang Phúc              | 2026-12-16 14:29:46.611952+07
 70A-00323    | Trần Xuân Trang            | Lê Xuân Khoa               | 2026-12-16 14:29:46.611952+07
 50A-00367    | Trần Văn Dũng              | Lê Xuân An                 | 2026-12-16 14:29:46.611952+07
 30A-00131    | Trần Văn Huế               | Lê Quang Hải               | 2026-12-16 14:29:46.611952+07
 50A-00192    | Trần Xuân Huế              | Lê Quang Dũng              | 2026-12-16 14:29:46.611952+07
 10A-00385    | Trần Quang Trang           | Lê Xuân Khánh              | 2026-12-16 14:29:46.611952+07
 10A-00070    | Trần Quang Hải             | Lê Quang Khánh             | 2026-12-16 14:29:46.611952+07
 10A-00105    | Trần Văn Lan               | Lê Xuân Khánh              | 2026-12-16 14:29:46.611952+07
 10A-00035    | Trần Xuân Hải              | Lê Văn Phúc                | 2026-12-16 14:29:46.611952+07
 10A-00210    | Trần Văn Bình              | Lê Quang Lan               | 2026-12-16 14:29:46.611952+07
 30A-00096    | Trần Quang Hải             | Lê Văn Lan                 | 2026-12-16 14:29:46.611952+07
 70A-00218    | Trần Xuân Huế              | Lê Văn Huế                 | 2026-12-16 14:29:46.611952+07
 50A-00087    | Trần Xuân An               | Lê Xuân An                 | 2026-12-16 14:29:46.611952+07
 70A-00113    | Trần Xuân An               | Lê Quang Dũng              | 2026-12-16 14:29:46.611952+07
 70A-00148    | Trần Quang Bình            | Lê Quang Phúc              | 2026-12-16 14:29:46.611952+07
 50A-00157    | Trần Văn Huế               | Lê Văn Khoa                | 2026-12-16 14:29:46.611952+07
 50A-00262    | Trần Văn Phúc              | Lê Văn Phúc                | 2026-12-16 14:29:46.611952+07
 70A-00008    | Trần Xuân Hải              | Lê Quang Lan               | 2026-12-16 14:29:46.611952+07
 50A-00122    | Trần Quang Bình            | Lê Xuân Khoa               | 2026-12-16 14:29:46.611952+07
 70A-00183    | Trần Văn Bình              | Lê Xuân Khánh              | 2026-12-16 14:29:46.611952+07
 70A-00043    | Trần Quang Lan             | Công ty TNHH Vận tải 46002 | 2026-12-16 14:29:46.611952+07
 30A-00166    | Trần Xuân Nam              | Lê Xuân Hải                | 2026-12-16 14:29:46.611952+07
 50A-00017    | Trần Quang Lan             | Lê Văn Huế                 | 2026-12-16 14:29:46.611952+07
 50A-00052    | Trần Văn An                | Lê Quang Hải               | 2026-12-16 14:29:46.611952+07
 70A-00078    | Trần Văn Lan               | Lê Văn Dũng                | 2026-12-16 14:29:46.611952+07
 30A-00026    | Trần Văn An                | Lê Xuân Cường              | 2026-12-16 14:29:46.611952+07
 10A-00140    | Trần Xuân Nam              | Lê Văn Cường               | 2026-12-16 14:29:46.611952+07
 70A-00358    | Công ty TNHH Vận tải 13101 | Lê Văn Dũng                | 2026-12-16 14:29:46.611952+07
 30A-00061    | Trần Xuân An               | Lê Xuân Nam                | 2026-12-16 14:29:46.611952+07
 50A-00437    | Trần Quang Lan             | Lê Quang Lan               | 2026-12-16 14:29:46.611952+07
(50 rows)

```

## Q07

**Mục đích:** 20 hồ sơ chờ duyệt lâu nhất.

File: `database/queries/q07_ho_so_cho_duyet_lau_nhat.sql`

```sql
-- Q07: Ho so cho duyet lau nhat (man hinh can bo dang ky)
SELECT r.request_id, r.request_type, r.submitted_at, now()::date - r.submitted_at::date AS ngay_cho,
       u.full_name AS nguoi_gui, v.plate_number
FROM registration_requests r
JOIN users u ON u.user_id = r.requester_id
LEFT JOIN vehicles v ON v.vehicle_id = r.vehicle_id
WHERE r.status = 'pending_approval'
ORDER BY r.submitted_at
LIMIT 20;

```

**Kết quả:**

```text
 request_id |   request_type   |         submitted_at          | ngay_cho |   nguoi_gui    | plate_number 
------------+------------------+-------------------------------+----------+----------------+--------------
      34909 | new_registration | 2026-12-02 14:29:46.611952+07 |       24 | Đặng Thu Dũng  | 
      34939 | new_registration | 2026-12-02 14:29:46.611952+07 |       24 | Đặng Văn Khoa  | 
      34969 | new_registration | 2026-12-02 14:29:46.611952+07 |       24 | Đặng Thu An    | 
      34999 | new_registration | 2026-12-02 14:29:46.611952+07 |       24 | Đặng Văn Hải   | 
      35029 | new_registration | 2026-12-02 14:29:46.611952+07 |       24 | Đặng Thu Lan   | 
      35059 | new_registration | 2026-12-02 14:29:46.611952+07 |       24 | Đặng Văn Bình  | 
      35089 | new_registration | 2026-12-02 14:29:46.611952+07 |       24 | Đặng Thu Huế   | 
      35119 | new_registration | 2026-12-02 14:29:46.611952+07 |       24 | Đặng Văn Nam   | 
      35149 | new_registration | 2026-12-02 14:29:46.611952+07 |       24 | Đặng Thu Bình  | 
      35179 | new_registration | 2026-12-02 14:29:46.611952+07 |       24 | Đặng Văn Khánh | 
      35209 | new_registration | 2026-12-02 14:29:46.611952+07 |       24 | Đặng Thu Phúc  | 
      35239 | new_registration | 2026-12-02 14:29:46.611952+07 |       24 | Đặng Văn Cường | 
      35269 | new_registration | 2026-12-02 14:29:46.611952+07 |       24 | Đặng Thu Khoa  | 
      35299 | new_registration | 2026-12-02 14:29:46.611952+07 |       24 | Đặng Văn Trang | 
      35329 | new_registration | 2026-12-02 14:29:46.611952+07 |       24 | Đặng Thu Dũng  | 
      35359 | new_registration | 2026-12-02 14:29:46.611952+07 |       24 | Đặng Văn Khoa  | 
      35389 | new_registration | 2026-12-02 14:29:46.611952+07 |       24 | Đặng Thu An    | 
      35419 | new_registration | 2026-12-02 14:29:46.611952+07 |       24 | Đặng Văn Hải   | 
      35449 | new_registration | 2026-12-02 14:29:46.611952+07 |       24 | Đặng Thu Lan   | 
      35479 | new_registration | 2026-12-02 14:29:46.611952+07 |       24 | Đặng Văn Bình  | 
(20 rows)

```

## Q08

**Mục đích:** Hợp đồng bảo hiểm hết hạn trong 30 ngày tới mà chưa gia hạn (tối đa 100).

File: `database/queries/q08_bao_hiem_sap_het_han.sql`

```sql
-- Q08: Hop dong bao hiem het han trong 30 ngay toi ma chua gia han (NOT EXISTS)
SELECT p.policy_id, p.certificate_code, v.plate_number, u.full_name AS chu_xe, p.end_date,
       p.end_date - (now() AT TIME ZONE 'Asia/Ho_Chi_Minh')::date AS con_ngay
FROM insurance_policies p
JOIN vehicles v ON v.vehicle_id = p.vehicle_id
JOIN users u    ON u.user_id = p.buyer_id
WHERE p.status = 'active'
  AND p.end_date BETWEEN (now() AT TIME ZONE 'Asia/Ho_Chi_Minh')::date AND (now() AT TIME ZONE 'Asia/Ho_Chi_Minh')::date + 30
  AND NOT EXISTS (SELECT 1 FROM insurance_policies n
                  WHERE n.vehicle_id = p.vehicle_id AND n.policy_id <> p.policy_id
                    AND n.status IN ('active', 'pending_payment') AND n.end_date > p.end_date)
ORDER BY p.end_date
LIMIT 100;

```

**Kết quả:**

```text
 policy_id | certificate_code | plate_number |           chu_xe           |  end_date  | con_ngay 
-----------+------------------+--------------+----------------------------+------------+----------
        76 | BH-0000000076    | 57B-00001    | Lê Thu Lan                 | 2026-12-31 |        5
       725 | BH-0000000725    | 17D-00015    | Lê Thu Nam                 | 2026-12-31 |        5
      1156 | BH-0000001156    | 17C-00024    | Lê Thu Cường               | 2026-12-31 |        5
      1805 | BH-0000001805    | 57E-00037    | Lê Thu Hải                 | 2026-12-31 |        5
      2236 | BH-0000002236    | 57D-00046    | Lê Thu Nam                 | 2026-12-31 |        5
      2885 | BH-0000002885    | 17F-00060    | Lê Thu Lan                 | 2026-12-31 |        5
      3316 | BH-0000003316    | 17E-00069    | Lê Thu Bình                | 2026-12-31 |        5
      3965 | BH-0000003965    | 57G-00082    | Lê Thu Cường               | 2026-12-31 |        5
      4396 | BH-0000004396    | 57F-00091    | Lê Thu Lan                 | 2026-12-31 |        5
      5045 | BH-0000005045    | 17A-00105    | Lê Thu Nam                 | 2026-12-31 |        5
      5476 | BH-0000005476    | 17G-00114    | Lê Thu Cường               | 2026-12-31 |        5
      6125 | BH-0000006125    | 57B-00127    | Lê Thu Bình                | 2026-12-31 |        5
      6556 | BH-0000006556    | 57A-00136    | Lê Thu Khánh               | 2026-12-31 |        5
      7205 | BH-0000007205    | 17C-00150    | Lê Thu Lan                 | 2026-12-31 |        5
      7636 | BH-0000007636    | 17B-00159    | Lê Thu Bình                | 2026-12-31 |        5
      8285 | BH-0000008285    | 57D-00172    | Lê Thu Cường               | 2026-12-31 |        5
      8716 | BH-0000008716    | 57C-00181    | Lê Thu Hải                 | 2026-12-31 |        5
      9365 | BH-0000009365    | 17E-00195    | Lê Thu Khánh               | 2026-12-31 |        5
      9796 | BH-0000009796    | 17D-00204    | Lê Thu Trang               | 2026-12-31 |        5
     10445 | BH-0000010445    | 57F-00217    | Lê Thu Bình                | 2026-12-31 |        5
     10876 | BH-0000010876    | 57E-00226    | Lê Thu Khánh               | 2026-12-31 |        5
     11525 | BH-0000011525    | 17G-00240    | Lê Thu Hải                 | 2026-12-31 |        5
     11956 | BH-0000011956    | 17F-00249    | Lê Thu Nam                 | 2026-12-31 |        5
     12605 | BH-0000012605    | 57A-00262    | Lê Thu Trang               | 2026-12-31 |        5
     13036 | BH-0000013036    | 57G-00271    | Lê Thu Hải                 | 2026-12-31 |        5
     13685 | BH-0000013685    | 17B-00285    | Lê Thu Khánh               | 2026-12-31 |        5
     14116 | BH-0000014116    | 17A-00294    | Lê Thu Lan                 | 2026-12-31 |        5
     14765 | BH-0000014765    | 57C-00307    | Lê Thu Nam                 | 2026-12-31 |        5
     15196 | BH-0000015196    | 57B-00316    | Lê Thu Cường               | 2026-12-31 |        5
     15845 | BH-0000015845    | 17D-00330    | Lê Thu Hải                 | 2026-12-31 |        5
     16276 | BH-0000016276    | 17C-00339    | Lê Thu Nam                 | 2026-12-31 |        5
     16925 | BH-0000016925    | 57E-00352    | Lê Thu Lan                 | 2026-12-31 |        5
     17356 | BH-0000017356    | 57D-00361    | Lê Thu Bình                | 2026-12-31 |        5
     18005 | BH-0000018005    | 17F-00375    | Lê Thu Cường               | 2026-12-31 |        5
     18436 | BH-0000018436    | 17E-00384    | Lê Thu Lan                 | 2026-12-31 |        5
     19085 | BH-0000019085    | 57G-00397    | Lê Thu Nam                 | 2026-12-31 |        5
     19516 | BH-0000019516    | 57F-00406    | Lê Thu Trang               | 2026-12-31 |        5
     20165 | BH-0000020165    | 17A-00420    | Lê Thu Bình                | 2026-12-31 |        5
     20596 | BH-0000020596    | 17G-00429    | Lê Thu Khánh               | 2026-12-31 |        5
     21245 | BH-0000021245    | 57B-00442    | Lê Thu Lan                 | 2026-12-31 |        5
     21676 | BH-0000021676    | 57A-00451    | Lê Thu Bình                | 2026-12-31 |        5
     22325 | BH-0000022325    | 17C-00465    | Lê Thu Trang               | 2026-12-31 |        5
     22756 | BH-0000022756    | 17B-00474    | Lê Thu Hải                 | 2026-12-31 |        5
     23405 | BH-0000023405    | 57D-00487    | Lê Thu Khánh               | 2026-12-31 |        5
     23836 | BH-0000023836    | 57C-00496    | Lê Thu Trang               | 2026-12-31 |        5
     24485 | BH-0000024485    | 17E-00510    | Lê Thu Bình                | 2026-12-31 |        5
     24916 | BH-0000024916    | 17D-00519    | Lê Thu Khánh               | 2026-12-31 |        5
     25565 | BH-0000025565    | 57F-00532    | Lê Thu Hải                 | 2026-12-31 |        5
     25996 | BH-0000025996    | 57E-00541    | Lê Thu Nam                 | 2026-12-31 |        5
     26645 | BH-0000026645    | 17G-00555    | Lê Thu Trang               | 2026-12-31 |        5
     27076 | BH-0000027076    | 17F-00564    | Lê Thu Hải                 | 2026-12-31 |        5
     27725 | BH-0000027725    | 57A-00577    | Lê Thu Cường               | 2026-12-31 |        5
     28156 | BH-0000028156    | 57G-00586    | Lê Thu Lan                 | 2026-12-31 |        5
     28805 | BH-0000028805    | 17B-00600    | Lê Thu Nam                 | 2026-12-31 |        5
     29236 | BH-0000029236    | 17A-00609    | Lê Thu Cường               | 2026-12-31 |        5
     29885 | BH-0000029885    | 57C-00622    | Lê Thu Hải                 | 2026-12-31 |        5
     30316 | BH-0000030316    | 57B-00631    | Lê Thu Nam                 | 2026-12-31 |        5
     30965 | BH-0000030965    | 17D-00645    | Lê Thu Lan                 | 2026-12-31 |        5
     31396 | BH-0000031396    | 17C-00654    | Lê Thu Bình                | 2026-12-31 |        5
     32045 | BH-0000032045    | 57E-00667    | Lê Thu Cường               | 2026-12-31 |        5
     32476 | BH-0000032476    | 57D-00676    | Lê Thu Lan                 | 2026-12-31 |        5
     33125 | BH-0000033125    | 17F-00690    | Lê Thu Nam                 | 2026-12-31 |        5
     33556 | BH-0000033556    | 17E-00699    | Lê Thu Trang               | 2026-12-31 |        5
     34205 | BH-0000034205    | 57G-00712    | Lê Thu Bình                | 2026-12-31 |        5
     34636 | BH-0000034636    | 57F-00721    | Lê Thu Khánh               | 2026-12-31 |        5
     35285 | BH-0000035285    | 17A-00735    | Lê Thu Lan                 | 2026-12-31 |        5
     35716 | BH-0000035716    | 17G-00744    | Lê Thu Bình                | 2026-12-31 |        5
     36365 | BH-0000036365    | 57B-00757    | Lê Thu Trang               | 2026-12-31 |        5
     36796 | BH-0000036796    | 57A-00766    | Lê Thu Hải                 | 2026-12-31 |        5
     37445 | BH-0000037445    | 17C-00780    | Lê Thu Khánh               | 2026-12-31 |        5
     37876 | BH-0000037876    | 17B-00789    | Lê Thu Trang               | 2026-12-31 |        5
     38525 | BH-0000038525    | 57D-00802    | Lê Thu Bình                | 2026-12-31 |        5
     38956 | BH-0000038956    | 57C-00811    | Lê Thu Cường               | 2026-12-31 |        5
     39605 | BH-0000039605    | 17E-00825    | Lê Thu Hải                 | 2026-12-31 |        5
     40036 | BH-0000040036    | 17D-00834    | Lê Thu Nam                 | 2026-12-31 |        5
     40685 | BH-0000040685    | 57F-00847    | Lê Thu Trang               | 2026-12-31 |        5
     41116 | BH-0000041116    | 57E-00856    | Lê Thu Hải                 | 2026-12-31 |        5
     41765 | BH-0000041765    | 17G-00870    | Lê Thu Cường               | 2026-12-31 |        5
     42196 | BH-0000042196    | 17F-00879    | Lê Thu Lan                 | 2026-12-31 |        5
     42845 | BH-0000042845    | 57A-00892    | Lê Thu Nam                 | 2026-12-31 |        5
     43276 | BH-0000043276    | 57G-00901    | Lê Thu Cường               | 2026-12-31 |        5
     43925 | BH-0000043925    | 17B-00915    | Lê Thu Hải                 | 2026-12-31 |        5
     44356 | BH-0000044356    | 17A-00924    | Lê Thu Khánh               | 2026-12-31 |        5
       152 | BH-0000000152    | 24C-00003    | Phạm Văn Dũng              | 2027-01-01 |        6
       584 | BH-0000000584    | 24B-00012    | Phạm Văn Nam               | 2027-01-01 |        6
      1232 | BH-0000001232    | 64D-00025    | Phạm Văn Phúc              | 2027-01-01 |        6
      1664 | BH-0000001664    | 64C-00034    | Phạm Văn Dũng              | 2027-01-01 |        6
      2312 | BH-0000002312    | 24E-00048    | Phạm Văn Huế               | 2027-01-01 |        6
      2744 | BH-0000002744    | 24D-00057    | Phạm Văn Phúc              | 2027-01-01 |        6
      3392 | BH-0000003392    | 64F-00070    | Phạm Văn Nam               | 2027-01-01 |        6
      3824 | BH-0000003824    | 64E-00079    | Phạm Văn Cường             | 2027-01-01 |        6
      4472 | BH-0000004472    | 24G-00093    | Phạm Văn Dũng              | 2027-01-01 |        6
      4904 | BH-0000004904    | 24F-00102    | Phạm Văn Nam               | 2027-01-01 |        6
      5552 | BH-0000005552    | 64A-00115    | Phạm Văn Khoa              | 2027-01-01 |        6
      5984 | BH-0000005984    | 64G-00124    | Phạm Văn An                | 2027-01-01 |        6
      6632 | BH-0000006632    | 24B-00138    | Phạm Văn Cường             | 2027-01-01 |        6
      7064 | BH-0000007064    | 24A-00147    | Phạm Văn Khoa              | 2027-01-01 |        6
      7712 | BH-0000007712    | 64C-00160    | Phạm Văn Nam               | 2027-01-01 |        6
      8144 | BH-0000008144    | 64B-00169    | Công ty TNHH Vận tải 56463 | 2027-01-01 |        6
      8792 | BH-0000008792    | 24D-00183    | Phạm Văn An                | 2027-01-01 |        6
(100 rows)

```

## Q09

**Mục đích:** Xe đang nợ phạt và không có bảo hiểm còn hiệu lực.

File: `database/queries/q09_no_phat_khong_co_bao_hiem.sql`

```sql
-- Q09: Xe dang no phat ma khong co bao hiem hieu luc (truy van con + NOT EXISTS)
SELECT d.vehicle_id, v.plate_number, d.so_vi_pham, d.tong_no
FROM (SELECT vehicle_id, count(*) AS so_vi_pham, sum(fine_amount) AS tong_no
      FROM violations
      WHERE vehicle_id IS NOT NULL AND status IN ('verified', 'notified')
      GROUP BY vehicle_id) d
JOIN vehicles v ON v.vehicle_id = d.vehicle_id
WHERE NOT EXISTS (SELECT 1 FROM insurance_policies p
                  WHERE p.vehicle_id = d.vehicle_id AND p.status = 'active'
                    AND p.end_date >= (now() AT TIME ZONE 'Asia/Ho_Chi_Minh')::date)
ORDER BY d.tong_no DESC NULLS LAST
LIMIT 50;

```

**Kết quả:**

```text
 vehicle_id | plate_number | so_vi_pham | tong_no  
------------+--------------+------------+----------
         34 | 44G-00000    |          8 | 70370000
         62 | 72G-00000    |         10 | 62190000
         40 | 50F-00000    |         11 | 61190000
         19 | 29F-00000    |         11 | 60730000
       3541 | 31G-00044    |          8 | 60540000
      74247 | 17F-00928    |          5 | 58540000
      52099 | 29F-00651    |          4 | 54450000
        147 | 77A-00001    |          7 | 53530000
      28572 | 22F-00357    |          4 | 52580000
      19746 | 76G-00246    |          5 | 52390000
       7577 | 67D-00094    |          7 | 52260000
       4409 | 19G-00055    |          5 | 52220000
      27208 | 18G-00340    |          5 | 52180000
      29519 | 89A-00368    |          3 | 50110000
       5451 | 21F-00068    |          4 | 45680000
      30525 | 55F-00381    |          3 | 45110000
      50092 | 22A-00626    |          4 | 45060000
       7015 | 65B-00087    |          3 | 44630000
       3082 | 52C-00038    |          6 | 43230000
      36519 | 49A-00456    |          5 | 43070000
       5255 | 65F-00065    |          7 | 42810000
      35845 | 15F-00448    |          3 | 42760000
      12162 | 12D-00152    |          4 | 42690000
       1187 | 77E-00014    |          5 | 42480000
      48793 | 83D-00609    |          6 | 42130000
        221 | 71E-00002    |          8 | 42070000
        236 | 86F-00002    |          8 | 41990000
          5 | 15F-00000    |          9 | 41340000
       6671 | 41A-00083    |          5 | 41260000
       9921 | 11C-00124    |          4 | 41100000
        434 | 44A-00005    |          5 | 40950000
      36020 | 30F-00450    |          4 | 40620000
       1910 | 80G-00023    |          5 | 40460000
      60246 | 16E-00753    |          3 | 40300000
      47214 | 24G-00590    |          3 | 40180000
      29110 | 80E-00363    |          6 | 40050000
       1041 | 11F-00013    |          5 | 39990000
      62450 | 60D-00780    |          3 | 39820000
      43252 | 62G-00540    |          4 | 39790000
      35740 | 70F-00446    |          3 | 39640000
        362 | 52F-00004    |          4 | 39610000
      10782 | 72C-00134    |          3 | 39530000
       2087 | 17B-00026    |          4 | 39460000
      12140 | 70C-00151    |          3 | 39460000
       9235 | 45C-00115    |          5 | 39390000
      16556 | 86B-00206    |          3 | 39330000
       1356 | 86F-00016    |          3 | 39310000
       2662 | 32C-00033    |          2 | 39300000
          3 | 13D-00000    |         12 | 39300000
       5589 | 79D-00069    |          4 | 39270000
(50 rows)

```

## Q10

**Mục đích:** Phí thu được, tiền bồi thường đã duyệt và tỷ lệ bồi thường theo công ty bảo hiểm.

File: `database/queries/q10_doanh_thu_boi_thuong_cong_ty_bh.sql`

```sql
-- Q10: Phi thu duoc va tien boi thuong theo cong ty bao hiem, ty le boi thuong (CTE + JOIN nhieu bang)
WITH prem AS (
  SELECT pr.insurer_id, sum(pp.amount) AS thu
  FROM policy_payments pp
  JOIN insurance_policies po ON po.policy_id = pp.policy_id
  JOIN insurance_products pr ON pr.product_id = po.product_id
  WHERE pp.status = 'success'
  GROUP BY pr.insurer_id),
clm AS (
  SELECT pr.insurer_id, count(*) AS so_yeu_cau,
         COALESCE(sum(c.approved_amount) FILTER (WHERE c.status IN ('approved', 'paid')), 0) AS da_duyet
  FROM insurance_claims c
  JOIN insurance_policies po ON po.policy_id = c.policy_id
  JOIN insurance_products pr ON pr.product_id = po.product_id
  GROUP BY pr.insurer_id)
SELECT i.name, prem.thu AS phi_thu_duoc, clm.so_yeu_cau, clm.da_duyet AS boi_thuong_da_duyet,
       round(100.0 * clm.da_duyet / prem.thu, 2) AS ty_le_boi_thuong_pct
FROM insurers i JOIN prem ON prem.insurer_id = i.insurer_id LEFT JOIN clm ON clm.insurer_id = i.insurer_id
ORDER BY i.insurer_id;

```

**Kết quả:**

```text
          name           | phi_thu_duoc | so_yeu_cau | boi_thuong_da_duyet | ty_le_boi_thuong_pct 
-------------------------+--------------+------------+---------------------+----------------------
 Công ty Bảo hiểm Demo A |  28032775000 |        618 |         13587200000 |                48.47
 Công ty Bảo hiểm Demo B |  26069950000 |        500 |         15262400000 |                58.54
(2 rows)

```

## Q11

**Mục đích:** Số xe, tiền nợ phạt và số vi phạm quá hạn theo trạng thái xe và tình trạng bảo hiểm.

File: `database/queries/q11_bao_cao_tinh_trang_xe_view.sql`

```sql
-- Q11: Bao cao so xe theo trang thai xe x tinh trang bao hiem (dung view v_vehicle_overview)
SELECT vehicle_status, insurance_status, count(*) AS so_xe, sum(unpaid_amount) AS tong_no_phat, sum(overdue_count) AS so_vp_qua_han
FROM v_vehicle_overview
GROUP BY vehicle_status, insurance_status
ORDER BY vehicle_status, insurance_status;

```

**Kết quả:**

```text
 vehicle_status | insurance_status | so_xe | tong_no_phat | so_vp_qua_han 
----------------+------------------+-------+--------------+---------------
 normal         | expired          |  7350 |  20611540000 |          6725
 normal         | expiring_30d     |  2375 |   6754130000 |          2186
 normal         | none             | 33750 |  91011730000 |         30213
 normal         | valid            | 31375 |  83205300000 |         27960
 stolen         | valid            |   100 |    302150000 |           105
 revoked        | valid            |    50 |     93180000 |            45
(6 rows)

```
