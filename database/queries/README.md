# Truy vấn nghiệp vụ

11 truy vấn, bao phủ: JOIN nhiều bảng, tổng hợp, truy vấn con/NOT EXISTS, CTE, hàm cửa sổ, lọc và phân trang. Kết quả chạy: [02-queries-results.md](../../docs/evidence/02-queries-results.md).

Các file này là truy vấn độc lập, backend không gọi trực tiếp. Cột "Dùng ở" ghi nghiệp vụ mà truy vấn phục vụ.

| File                                      | Mục đích                                       | Kỹ thuật                   | Đầu vào                                     | Dùng ở                 | Người phụ trách |
| ----------------------------------------- | ---------------------------------------------- | -------------------------- | ------------------------------------------- | ---------------------- | --------------- |
| `q01_vi_pham_qua_han_nop_phat.sql`        | Vi phạm quá hạn và tiền phạt trễ ước tính      | JOIN, lọc, LIMIT           | Ngày hiện tại; tối đa 50 dòng               | Cán bộ xử lý vi phạm   | Khoa            |
| `q02_chu_xe_vi_pham_nhieu_nhat.sql`       | Chủ xe vi phạm nhiều nhất                      | Tổng hợp, `RANK()`         | Không có; lấy hạng 1–10                     | Báo cáo vi phạm        | Khoa            |
| `q03_tien_phat_chua_nop_theo_loi.sql`     | Tiền phạt chưa nộp theo loại lỗi               | Tổng hợp, `SUM() OVER`     | Không có                                    | Báo cáo tiền phạt      | Khoa            |
| `q04_vi_pham_theo_camera_thang.sql`       | Top 3 camera mỗi tháng                         | CTE, `ROW_NUMBER()`        | Ngày hiện tại; 12 tháng gần nhất            | Báo cáo theo camera    | Khoa            |
| `q05_lich_su_vi_pham_cua_xe.sql`          | Lịch sử vi phạm của một xe                     | JOIN, phân trang           | `vehicle_id = 100`, `LIMIT 20 OFFSET 0`     | Màn hình "Xe của tôi"  | Khoa            |
| `q06_lich_su_sang_ten.sql`                | Các lần sang tên gần nhất                      | CTE, `LAG()`, JOIN         | Không có; tối đa 50 dòng                    | Tra cứu lịch sử sở hữu | Khoa            |
| `q07_ho_so_cho_duyet_lau_nhat.sql`        | Hồ sơ chờ duyệt lâu nhất                       | JOIN, LEFT JOIN, sắp xếp   | Ngày hiện tại; tối đa 20 dòng               | Cán bộ đăng ký         | Khoa            |
| `q08_bao_hiem_sap_het_han.sql`            | Bảo hiểm sắp hết hạn chưa gia hạn              | JOIN, `NOT EXISTS`         | Ngày hiện tại; 30 ngày tới, tối đa 100 dòng | Nhân viên bảo hiểm     | Khoa            |
| `q09_no_phat_khong_co_bao_hiem.sql`       | Xe nợ phạt không có bảo hiểm hiệu lực          | Truy vấn con, `NOT EXISTS` | Ngày hiện tại; tối đa 50 dòng               | Rà soát vi phạm        | Khoa            |
| `q10_doanh_thu_boi_thuong_cong_ty_bh.sql` | Phí thu, bồi thường đã duyệt, tỷ lệ bồi thường | CTE, `FILTER`, JOIN        | Không có                                    | Báo cáo bảo hiểm       | Khoa            |
| `q11_bao_cao_tinh_trang_xe_view.sql`      | Số xe theo trạng thái và tình trạng bảo hiểm   | View, tổng hợp             | View `v_vehicle_overview`                   | Báo cáo tổng quan xe   | Khoa            |
