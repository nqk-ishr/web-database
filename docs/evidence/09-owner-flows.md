# Minh chứng 3 luồng web chủ xe với CSDL thật (Issue #28)

Môi trường chạy thử ngày 02/01/2027: PostgreSQL 16, backend uvicorn, web chạy bằng Vite dev, `VITE_USE_MOCK=false`, dữ liệu seed mới. Chạy bằng trình duyệt tự động. Chưa chạy bằng Docker.

## Luồng 1: Đăng ký xe và sang tên

| Bước | Thao tác | Kết quả mong đợi | Kết quả thực tế | Ảnh |
|---|---|---|---|---|
| 1 | `bao.truong`: Đăng ký xe mới, điền số khung, số máy, năm | Form nhận đủ dữ liệu | Đạt |  |
| 2 | Bấm "Gửi hồ sơ" | Mở trang hồ sơ, chờ cán bộ duyệt | Đạt | `01-ho-so-dang-ky-da-gui` |
| 3 | `canbo_dk01`: Duyệt, cấp biển 51K-123.45 | Hồ sơ được duyệt | Đạt |  |
| 4 | `canbo_dk01`: xem hồ sơ sau khi duyệt | Trạng thái đã duyệt, có biển số | Đạt | `02-ho-so-dang-ky-da-duyet` |
| 5 | `bao.truong`: Sang tên xe 51K-123.45, CCCD 079076055555, tích xác nhận | Hiện đúng tên người nhận | Đạt |  |
| 6 | Gửi hồ sơ sang tên | Chờ bên mua xác nhận | Đạt |  |
| 7 | `kim.dinh`: Xác nhận nhận xe | Hồ sơ chuyển sang chờ cán bộ duyệt | Đạt | `03-ben-nhan-xac-nhan` |
| 8 | `canbo_dk01`: Duyệt sang tên | Hồ sơ được duyệt | Đạt |  |
| 9 | `kim.dinh`: mở trang xe 51K-123.45 | Chủ hiện hành là bên mua | Đạt | `04-xe-ve-chu-moi` |

![01-ho-so-dang-ky-da-gui](img/owner-flows/01-ho-so-dang-ky-da-gui.png)

![02-ho-so-dang-ky-da-duyet](img/owner-flows/02-ho-so-dang-ky-da-duyet.png)

![03-ben-nhan-xac-nhan](img/owner-flows/03-ben-nhan-xac-nhan.png)

![04-xe-ve-chu-moi](img/owner-flows/04-xe-ve-chu-moi.png)

## Luồng 2: Xem vi phạm và nộp phạt

| Bước | Thao tác | Kết quả mong đợi | Kết quả thực tế | Ảnh |
|---|---|---|---|---|
| 1 | `bao.truong`: mở Vi phạm của tôi | Có vi phạm chưa nộp | Đạt |  |
| 2 | Mở vi phạm chưa nộp | Có tiền phạt, hạn nộp, nút Nộp phạt | Đạt | `05-vi-pham-chua-nop` |
| 3 | Nộp phạt, tích "Mô phỏng cổng thanh toán lỗi" | Báo thất bại, vi phạm vẫn chưa nộp | Đạt | `06-thanh-toan-that-bai` |
| 4 | Bỏ tích, thanh toán lại | Báo thành công, trạng thái đã nộp | Đạt | `07-nop-thanh-cong` |

![05-vi-pham-chua-nop](img/owner-flows/05-vi-pham-chua-nop.png)

![06-thanh-toan-that-bai](img/owner-flows/06-thanh-toan-that-bai.png)

![07-nop-thanh-cong](img/owner-flows/07-nop-thanh-cong.png)

## Luồng 3: Mua bảo hiểm và gửi yêu cầu bồi thường

| Bước | Thao tác | Kết quả mong đợi | Kết quả thực tế | Ảnh |
|---|---|---|---|---|
| 1 | `kim.dinh`: Mua bảo hiểm cho 51K-567.89, chọn gói | Hiện phí và thời hạn | Đạt |  |
| 2 | Tạo hợp đồng | Chờ thanh toán | Đạt |  |
| 3 | Thanh toán phí | Hợp đồng có hiệu lực | Đạt | `08-hop-dong-hieu-luc` |
| 4 | `bao.truong`: Gửi yêu cầu bồi thường cho xe 59X3-123.45, điền sự việc | Form nhận dữ liệu | Đạt |  |
| 5 | Gửi yêu cầu | Mở trang yêu cầu vừa tạo | Đạt | `09-yeu-cau-boi-thuong-da-gui` |

![08-hop-dong-hieu-luc](img/owner-flows/08-hop-dong-hieu-luc.png)

![09-yeu-cau-boi-thuong-da-gui](img/owner-flows/09-yeu-cau-boi-thuong-da-gui.png)

## Trạng thái đang tải, không có dữ liệu, lỗi

Đã thử bằng trình duyệt tự động: giữ API (đang tải), trả lỗi 500 (lỗi), trả danh sách rỗng hoặc lỗi 404 (trống hoặc không tìm thấy). Mọi trường hợp dưới đây đạt.

| Trang | API đã thử | Đang tải | Lỗi | Rỗng / không tìm thấy |
|---|---|---|---|---|
| Xe, hồ sơ, vi phạm, hợp đồng, bồi thường (danh sách) | danh sách tương ứng | Đạt | Đạt | Đạt |
| Chi tiết xe | xe, lịch sử sở hữu, lịch sử sự kiện, hồ sơ của tôi | Đạt | Đạt | Đạt |
| Chi tiết hồ sơ | hồ sơ, tệp đính kèm | Đạt | Đạt | Đạt |
| Chi tiết vi phạm | vi phạm | Đạt | Đạt | Đạt (404) |
| Chi tiết hợp đồng | hợp đồng | Đạt | Đạt | Đạt (404) |
| Chi tiết bồi thường | yêu cầu, tệp đính kèm | Đạt | Đạt | Đạt |
| Đăng ký xe | loại xe | Đạt | Đạt | Đạt |
| Sang tên | xe, hồ sơ của tôi | Đạt | Đạt | Đạt |
| Mua bảo hiểm | xe, hợp đồng, gói bảo hiểm | Đạt | Đạt | Đạt |
| Gửi yêu cầu bồi thường | hợp đồng, xe, yêu cầu, lịch sử sở hữu | Đạt | Đạt | Đạt |

Ảnh tiêu biểu:

- Đang tải: hiện "Đang tải…".

![10-dang-tai](img/owner-flows/10-dang-tai.png)

- Không có dữ liệu: hiện thông báo trống.

![11-khong-co-du-lieu](img/owner-flows/11-khong-co-du-lieu.png)

- API lỗi: hiện hộp lỗi và nút "Thử lại".

![12-loi](img/owner-flows/12-loi.png)

## Lỗi tìm thấy và đã sửa

| Lỗi | Cách sửa |
|---|---|
| Trang chủ, thẻ xe và chi tiết xe chỉ đếm vi phạm "Đã thông báo": xe có vi phạm "Đã xác minh" vẫn báo không có vi phạm | Đếm bằng `blocking_violations` (đã xác minh và đã thông báo), ghi "vi phạm chưa hoàn tất"; đã kiểm tra với `hieu.chau`, xe 51H-789.01 |
| Chi tiết xe không xử lý đang tải, lỗi của lịch sử sở hữu, lịch sử sự kiện và hồ sơ của tôi | Thêm trạng thái đang tải, lỗi, rỗng; chưa tải được hồ sơ thì chưa cho sang tên |
| Gửi yêu cầu bồi thường không báo khi lịch sử sở hữu đang tải hoặc lỗi | Thêm trạng thái đang tải, lỗi |
| Đăng ký xe, mua bảo hiểm không có thông báo khi danh sách rỗng | Thêm thông báo |
| Chi tiết vi phạm "Đã xác minh" không giải thích vì sao không có nút nộp | Thêm dòng giải thích |
| `dev:owner` và `dev:staff` chạy cùng lúc bị lỗi 504, trang trắng (chung cache Vite) | Tách `cacheDir` theo từng cổng |

Ghi chú: ô mô phỏng thanh toán lỗi chỉ có khi chạy dev, bản build Docker không có.