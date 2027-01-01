# Mô tả API

Backend FastAPI, 90 API. Bản tương tác (Swagger): `/api/docs`; bản OpenAPI: `/api/openapi.json`. Chạy cục bộ thì mở http://localhost:8000/api/docs.

## Quy ước chung

- Mọi đường dẫn bên dưới đều có tiền tố `/api`. Ví dụ `/auth/login` là `/api/auth/login`.
- Dữ liệu vào và ra là JSON, trừ tải tệp lên (`multipart/form-data`) và tải tệp xuống.
- Ngày dạng `2026-12-28`; thời điểm dạng ISO 8601 kèm múi giờ, ví dụ `2026-12-28T08:30:00+07:00`. Tiền là số nguyên đồng.
- Trường có dấu `?` là không bắt buộc.

### Xác thực và vai trò

Gửi token nhận được khi đăng nhập trong header: `Authorization: Bearer <access_token>`. Token hết hạn sau `JWT_EXPIRE_MINUTES` phút (mặc định 60).

| Mã trong tài liệu | Mã trong hệ thống | Vai trò |
|---|---|---|
| CX | `owner` | Chủ xe |
| ĐK | `registrar` | Cán bộ đăng ký |
| VP | `violation_officer` | Cán bộ xử lý vi phạm |
| BH | `insurance_staff` | Nhân viên bảo hiểm |
| QT | `admin` | Quản trị |

Chủ xe chỉ xem được dữ liệu của mình, nhân viên bảo hiểm chỉ xem được dữ liệu của công ty mình. Khi xem một bản ghi ngoài phạm vi, API trả 404 để không lộ bản ghi có tồn tại.

### Phân trang

API ghi "phân trang" nhận `page` (từ 1, mặc định 1) và `size` (1 đến 100, mặc định 20), trả về:

```json
{ "items": [], "total": 0, "page": 1, "size": 20, "pages": 0 }
```

Tham số `sort` nhận `oldest` hoặc `newest`. `from_date` và `to_date` lọc theo ngày, giờ Việt Nam.

### Mã lỗi

Lỗi nghiệp vụ có dạng `{ "detail": "<thông báo tiếng Việt>" }`. Riêng 422 trả `detail` là danh sách các trường sai.

| Mã | Khi nào |
|---|---|
| 400 | Dữ liệu không hợp lệ về nghiệp vụ, tham chiếu không tồn tại, sai mật khẩu khi đăng nhập |
| 401 | Thiếu token, token sai hoặc hết hạn, tài khoản đã khóa |
| 403 | Sai vai trò, hoặc thao tác trên bản ghi của người khác |
| 404 | Không tìm thấy, hoặc bản ghi ngoài phạm vi được xem |
| 409 | Sai trạng thái, vi phạm ràng buộc CSDL (trùng, chồng thời gian, ngoài khung phạt), xung đột đồng thời |
| 413, 415 | Tệp quá 5 MB; tệp không phải PDF, JPG, PNG |
| 422 | Sai kiểu dữ liệu, thiếu trường, giá trị ngoài khoảng cho phép |
| 429 | Đăng nhập sai 5 lần trong 5 phút |
| 503 | Không kết nối được cơ sở dữ liệu |

Các mã 401, 403 (sai vai trò) và 422 áp dụng cho mọi API cần đăng nhập nên không nhắc lại. Cột "Lỗi riêng" chỉ ghi lỗi đặc trưng.

## 1. Xác thực

| API | Vai trò | Dữ liệu vào | Dữ liệu ra | Lỗi riêng |
|---|---|---|---|---|
| `POST /auth/login` | Không cần đăng nhập | `username`, `password`, `portal?` (`owner` hoặc `staff`) | `access_token`, `token_type`, `user` (`user_id`, `username`, `full_name`, `role`) | 400 sai tài khoản; 403 bị khóa hoặc sai web; 429 |
| `POST /auth/register` | Không cần đăng nhập | `username` (3–50), `password` (8–72), `full_name`, `citizen_id` (9–12 chữ số), `phone?`, `email?` | 201: `user_id`, `username`, `full_name`, `role` (luôn là `owner`) | 409 trùng tên đăng nhập, CCCD, email |
| `GET /auth/me` | Mọi vai trò | | `user_id`, `username`, `full_name`, `phone`, `email`, `insurer_id`, `role` | |
| `POST /auth/change-password` | Mọi vai trò | `old_password`, `new_password` (8–72) | `ok` | 400 mật khẩu hiện tại sai |

## 2. Danh mục và tra cứu

| API | Vai trò | Dữ liệu vào | Dữ liệu ra | Lỗi riêng |
|---|---|---|---|---|
| `GET /catalog/vehicle-types` | Mọi vai trò | | Danh sách `vehicle_type_id`, `name`, `usage_purpose` | |
| `GET /catalog/violation-types` | VP, QT | | Danh sách lỗi đang dùng: `violation_type_id`, `code`, `description`, `min_fine`, `max_fine` | |
| `GET /catalog/cameras` | VP, QT | | Danh sách `camera_id`, `code`, `location_name` | |
| `GET /search` | Mọi vai trò | `q` (2–50 ký tự) | Danh sách `kind` (`vehicle`, `violation`, `request`, `policy`, `claim`, `user`), `id`, `title`, `subtitle`; tối đa 5 dòng mỗi loại. Mỗi vai trò chỉ tìm trong dữ liệu được xem; `title` là `null` khi hợp đồng chưa có số chứng nhận | |
| `GET /users/lookup` | CX | `citizen_id` | `user_id`, `full_name` của người mua | 404 không có chủ xe khác với CCCD này |

## 3. Phương tiện

| API | Vai trò | Dữ liệu vào | Dữ liệu ra | Lỗi riêng |
|---|---|---|---|---|
| `GET /vehicles/mine` | CX | | Danh sách xe đang sở hữu, kèm `unpaid_violations`, `blocking_violations`, `policy` | |
| `GET /me/vehicles` | CX | | Danh sách rút gọn: `vehicle_id`, `plate_number`, `status`, `manufacture_year`, `vehicle_type`, `owned_since` | |
| `GET /vehicles` | ĐK, VP, QT | `q?` (biển số, số khung, số máy, tên hoặc CCCD chủ xe), `status?` (`normal`, `stolen`, `revoked`), `vehicle_type_id?`, phân trang | Trang xe kèm chủ hiện tại | |
| `GET /vehicles/{vid}` | CX, ĐK, VP, QT | | Thông tin xe, chủ hiện tại, số vi phạm chưa nộp, hợp đồng bảo hiểm | 404 |
| `GET /vehicles/{vid}/ownership` | CX, ĐK, VP, QT | | Lịch sử chủ xe: `owner_name`, `valid_from`, `valid_to` | 404 |
| `GET /vehicles/{vid}/history` | CX, ĐK, VP, QT | | Lịch sử sự kiện: `event_type`, `old_status`, `new_status`, `reason`, `changed_at`, `actor_name` | 404 |
| `POST /vehicles/{vid}/found` | ĐK | `reason` | `vehicle_id`, `status` = `normal` | 404; 409 xe không ở trạng thái Báo mất |
| `POST /vehicles/{vid}/revoke` | ĐK | `reason` | `vehicle_id`, `status` = `revoked` | 404; 409 xe không ở trạng thái Báo mất |

## 4. Hồ sơ đăng ký và sang tên

Trạng thái: `pending_confirmation` (chờ bên mua) → `pending_approval` (chờ duyệt) → `approved`, `rejected` hoặc `needs_more_info`. Hồ sơ đang mở có thể chuyển sang `cancelled`. Đăng ký mới bắt đầu từ `pending_approval`.

| API | Vai trò | Dữ liệu vào | Dữ liệu ra | Lỗi riêng |
|---|---|---|---|---|
| `POST /requests/registration` | CX | `vehicle_type_id`, `chassis_number`, `engine_number`, `manufacture_year` (1950–2100) | 201: `request_id`, `status` | 400 loại xe không tồn tại; 409 trùng số khung hoặc số máy |
| `POST /requests/transfer` | CX | `vehicle_id`, `buyer_id` | 201: `request_id`, `status` | 400 bên mua không hợp lệ; 409 không phải chủ xe, xe không ở trạng thái Bình thường, còn nợ phạt, đã có hồ sơ đang mở |
| `GET /me/requests` | CX | | Hồ sơ mình gửi hoặc mình là bên mua | |
| `POST /requests/{rid}/confirm` | CX (bên mua) | | `request_id`, `status` = `pending_approval` | 403 không phải bên mua; 404; 409 |
| `POST /requests/{rid}/decline` | CX (bên mua) | | `request_id`, `status` = `cancelled` | 403 không phải bên mua; 404; 409 |
| `POST /requests/{rid}/cancel` | CX (người gửi) | `reason?` (không có lý do thì không gửi body) | `request_id`, `status` = `cancelled` | 403 không phải người gửi; 404; 409 |
| `POST /requests/{rid}/resubmit` | CX (người gửi) | | `request_id`, `status` = `pending_approval` | 403 không phải người gửi; 404; 409 |
| `GET /requests` | ĐK, QT | `status?` (mặc định `pending_approval`, `all` là tất cả), `request_type?` (`new_registration`, `transfer`), `q?`, `from_date?`, `to_date?`, `sort?`, phân trang | Trang hồ sơ | 400 `from_date` sau `to_date` |
| `GET /requests/{rid}` | CX, ĐK, QT | | Chi tiết hồ sơ, `unpaid_violations`, `history` | 404 |
| `POST /requests/{rid}/approve` | ĐK | `plate_number?` (bắt buộc khi đăng ký mới; gửi `{}` khi sang tên) | `request_id`, `status`, `vehicle_id`, `plate_number` (đăng ký mới) | 400 thiếu biển số; 404; 409 sai trạng thái, trùng biển số, chủ xe còn nợ phạt |
| `POST /requests/{rid}/reject` | ĐK | `note` | `request_id`, `status` = `rejected` | 404; 409 |
| `POST /requests/{rid}/request-info` | ĐK | `note` | `request_id`, `status` = `needs_more_info` | 404; 409 |

## 5. Vi phạm và nộp phạt

Trạng thái: `recorded` → `verified` → `notified` → `paid`. Từ `recorded` hoặc `verified` có thể chuyển sang `cancelled`. Quá hạn được suy ra từ `due_date`; phạt trễ 0,05% mỗi ngày.

| API | Vai trò | Dữ liệu vào | Dữ liệu ra | Lỗi riêng |
|---|---|---|---|---|
| `POST /violations` | VP | `plate_number`, `violation_type_id`, `camera_id`, `occurred_at` | 201: `violation_id`, `vehicle_id`, `liable_owner_id`, `status` | 400 loại lỗi hoặc camera không tồn tại, loại lỗi đã ngừng dùng |
| `GET /violations` | VP, QT | `status?` (mặc định `recorded`, `all` là tất cả), `violation_type_id?`, `camera_id?`, `plate?`, `overdue?`, `unmatched?`, `from_date?`, `to_date?`, `sort?`, phân trang | Trang vi phạm | 400 `from_date` sau `to_date` |
| `GET /violations/mine` | CX | | Vi phạm mình phải chịu, kèm `vehicle_id`, `is_overdue`, `late_fee` | |
| `GET /me/violations` | CX | | Như trên, tên trường theo CSDL (`plate_number_captured`, `description`) | |
| `GET /violations/{vid}` | CX, VP, QT | | Chi tiết vi phạm, `late_fee`, `payments` | 404 |
| `POST /violations/{vid}/verify` | VP | | `violation_id`, `status` = `verified`, `warnings` (xe báo mất, xe có bảo hiểm) | 404; 409 sai trạng thái, chưa xác định được chủ xe |
| `POST /violations/{vid}/notify` | VP | `fine_amount`, `due_date` | `violation_id`, `status` = `notified`, `decision_number` | 400 hạn nộp ở quá khứ; 404; 409 mức phạt ngoài khung |
| `POST /violations/{vid}/cancel` | VP | `reason` | `violation_id`, `status` = `cancelled` | 404; 409 |
| `POST /violations/{vid}/pay` | CX (người chịu phạt) | `simulate_fail?` (mô phỏng cổng thanh toán lỗi) | `payment_id`, `total_amount`, `status` (`success` hoặc `failed`), `gateway_ref`, `violation_status` | 403 không phải người chịu phạt; 404; 409 đã nộp hoặc sai trạng thái |

Khi `simulate_fail` là `true`, API vẫn trả 200 với `status` = `failed`; vi phạm giữ nguyên `notified` và nộp lại được.

## 6. Hợp đồng bảo hiểm

Trạng thái: `pending_payment` → `active` hoặc `cancelled`. Hết hạn được suy ra từ `end_date`.

| API | Vai trò | Dữ liệu vào | Dữ liệu ra | Lỗi riêng |
|---|---|---|---|---|
| `GET /insurance/products` | CX | `vehicle_id` | Gói hợp với loại xe: `product_id`, `insurer`, `name`, `premium`, `term_months`, `liability_limit`, `includes_theft` | |
| `POST /policies` | CX | `vehicle_id`, `product_id`, `start_date` | 201: `policy_id`, `status`, `start_date`, `end_date`, `premium` | 400 ngày bắt đầu ở quá khứ, gói hoặc công ty đã ngừng; 409 không phải chủ xe, gói sai loại xe, đã có hợp đồng chờ thanh toán |
| `GET /me/policies` | CX | | Hợp đồng mình đã mua, kèm `is_expired` | |
| `GET /policies` | BH, QT | `status?` (mặc định `all`; `pending_payment`, `active`, `expired`, `cancelled`), `q?`, `sort?`, phân trang | Trang hợp đồng | |
| `GET /policies/{pid}` | CX, BH, QT | | Chi tiết hợp đồng, `payments`, `claims` | 404 |
| `POST /policies/{pid}/pay` | CX (người mua) | `simulate_fail?` | `policy_payment_id`, `amount`, `status`, `gateway_ref`, `policy_status`, `certificate_code` | 403 không phải người mua; 404; 409 sai trạng thái, chồng thời gian hiệu lực |
| `POST /policies/{pid}/cancel` | CX (người mua) | | `policy_id`, `status` = `cancelled` | 403 không phải người mua; 404; 409 không còn chờ thanh toán |

## 7. Yêu cầu bồi thường

Trạng thái: `pending_review` → `approved`, `rejected` hoặc `needs_more_info`; `approved` → `paid`. Chủ xe rút được khi yêu cầu còn `pending_review` hoặc `needs_more_info`.

| API | Vai trò | Dữ liệu vào | Dữ liệu ra | Lỗi riêng |
|---|---|---|---|---|
| `POST /claims` | CX | `policy_id`, `claim_type` (`accident`, `theft`), `event_time`, `event_location`, `description?`, `requested_amount` | 201: `claim_id`, `status` | 409 hợp đồng không hiệu lực, sự kiện ngoài thời hạn, không phải chủ xe lúc xảy ra, gói không có quyền lợi mất cắp |
| `GET /me/claims` | CX | | Yêu cầu mình đã gửi | |
| `POST /claims/{cid}/cancel` | CX (người gửi) | `reason?` (không có lý do thì không gửi body) | `claim_id`, `status` = `cancelled` | 403 không phải người gửi; 404; 409 |
| `POST /claims/{cid}/supplement` | CX (người gửi) | `description?` | `claim_id`, `status` = `pending_review` | 403 không phải người gửi; 404; 409 |
| `GET /claims` | BH, QT | `status?` (mặc định `pending_review`, `all` là tất cả), `claim_type?`, `q?`, `from_date?`, `to_date?`, `sort?`, phân trang | Trang yêu cầu | 400 `from_date` sau `to_date` |
| `GET /claims/{cid}` | CX, BH, QT | | Chi tiết yêu cầu, hợp đồng, xe | 404 |
| `POST /claims/{cid}/approve` | BH | `approved_amount`, `note?` | `claim_id`, `status`, `approved_amount`; mất cắp thêm `cancelled_requests`, `cancelled_policies`, `vehicle_status` | 400 duyệt vượt số đề nghị; 403 khác công ty; 404; 409 sai trạng thái, vượt hạn mức |
| `POST /claims/{cid}/reject` | BH | `note` | `claim_id`, `status` = `rejected` | 403 khác công ty; 404; 409 |
| `POST /claims/{cid}/request-info` | BH | `note` | `claim_id`, `status` = `needs_more_info` | 403 khác công ty; 404; 409 |
| `POST /claims/{cid}/pay` | BH | | `claim_id`, `status` = `paid` | 403 khác công ty; 404; 409 |

## 8. Tệp đính kèm

Nhận PDF, JPG, PNG; tối đa 5 MB mỗi tệp, 10 tệp mỗi hồ sơ hoặc yêu cầu. Thông tin tệp gồm `attachment_id`, `original_name`, `content_type`, `size_bytes`, `uploaded_by`, `created_at`.

| API | Vai trò | Dữ liệu vào | Dữ liệu ra | Lỗi riêng |
|---|---|---|---|---|
| `POST /requests/{rid}/attachments` | CX (người gửi) | `file` | 201: thông tin tệp | 400 tệp rỗng; 404; 409 hồ sơ đã đóng hoặc đủ 10 tệp; 413; 415 |
| `GET /requests/{rid}/attachments` | CX, ĐK, QT | | Danh sách tệp | 404 |
| `POST /claims/{cid}/attachments` | CX (người gửi) | `file` | 201: thông tin tệp | 400 tệp rỗng; 404; 409 yêu cầu đã đóng hoặc đủ 10 tệp; 413; 415 |
| `GET /claims/{cid}/attachments` | CX, BH, QT | | Danh sách tệp | 404 |
| `GET /attachments/{aid}` | CX, ĐK, BH, QT | | Nội dung tệp | 404 |
| `DELETE /attachments/{aid}` | CX (người tải lên) | | `ok` | 404; 409 hồ sơ hoặc yêu cầu đã đóng |

## 9. Báo cáo

| API | Vai trò | Dữ liệu vào | Dữ liệu ra | Lỗi riêng |
|---|---|---|---|---|
| `GET /reports/violations` | VP, QT | `from_date?`, `to_date?` | `by_type`, `by_month`, `by_status`: số vi phạm, tổng tiền phạt | |
| `GET /reports/unpaid-fines` | VP, QT | phân trang | Trang xe còn nợ phạt, tiền phạt giảm dần: `plate_number`, `owner`, `violations`, `total_fine`, `overdue_violations`, `late_fee` | |
| `GET /reports/insurance` | BH, QT | | `expiring_30_days`, `premium_by_month`, `payout_by_month`, `by_vehicle_type` | |
| `GET /reports/vehicle-overview` | ĐK, QT | | `by_status`, `totals`: số xe theo trạng thái và bảo hiểm, nợ phạt (đọc từ view `v_vehicle_overview`) | |

## 10. Quản trị

| API | Vai trò | Dữ liệu vào | Dữ liệu ra | Lỗi riêng |
|---|---|---|---|---|
| `GET /admin/roles` | QT | | Danh sách `role_id`, `code`, `name` | |
| `GET /admin/insurers` | QT | | Danh sách `insurer_id`, `code`, `name`, `is_active` | |
| `GET /admin/users` | QT | `role?`, `is_active?`, `q?`, phân trang | Trang tài khoản | |
| `GET /admin/users/{uid}` | QT | | Chi tiết tài khoản | 404 |
| `POST /admin/users` | QT | `username`, `full_name`, `role`, `password?`, `insurer_id?` (bắt buộc với BH), `citizen_id?`, `phone?`, `email?` | 201: tài khoản; kèm `temporary_password` nếu không gửi `password` | 400 sai `insurer_id`; 409 trùng tên đăng nhập, CCCD, email |
| `PATCH /admin/users/{uid}` | QT | `full_name?`, `phone?`, `email?`, `insurer_id?` | Tài khoản sau khi sửa | 400 không có trường nào; 404; 409 trùng email |
| `POST /admin/users/{uid}/deactivate` | QT | | Tài khoản, `is_active` = `false` | 400 tự khóa mình; 404 |
| `POST /admin/users/{uid}/activate` | QT | | Tài khoản, `is_active` = `true` | 404 |
| `POST /admin/users/{uid}/reset-password` | QT | `new_password?` | `user_id`, kèm `temporary_password` nếu không gửi `new_password` | 404 |
| `GET /admin/audit-log` | QT | `actor_id?`, `action?`, `entity_type?`, `entity_id?`, `from_date?`, `to_date?`, phân trang | Trang nhật ký, mới nhất trước | 400 `from_date` sau `to_date` |

## 11. Quản lý danh mục

Không có API xóa: loại lỗi, công ty và gói bảo hiểm ngừng dùng bằng `is_active` = `false`. Các API `GET` ở đây trả cả mục đã ngừng dùng, không phân trang. `PATCH` chỉ đổi trường được gửi. Mỗi thao tác thêm, sửa ghi một dòng vào `audit_log`. So trùng không phân biệt hoa thường.

`code` chỉ gồm chữ không dấu, số, `.`, `_`, `-`. Danh sách công ty bảo hiểm: `GET /admin/insurers` ở mục 10.

| API | Vai trò | Dữ liệu vào | Dữ liệu ra | Lỗi riêng |
|---|---|---|---|---|
| `GET /admin/vehicle-types` | QT | | Danh sách `vehicle_type_id`, `name`, `usage_purpose` | |
| `POST /admin/vehicle-types` | QT | `name`, `usage_purpose` | 201: loại xe | 409 trùng cả tên và công năng |
| `PATCH /admin/vehicle-types/{tid}` | QT | `name?`, `usage_purpose?` | Loại xe sau khi sửa | 400 không có trường nào; 404; 409 trùng |
| `GET /admin/violation-types` | QT | | Danh sách `violation_type_id`, `code`, `description`, `min_fine`, `max_fine`, `is_active` | |
| `POST /admin/violation-types` | QT | `code`, `description`, `min_fine`, `max_fine` | 201: loại lỗi | 409 trùng mã; 422 `min_fine` lớn hơn `max_fine` |
| `PATCH /admin/violation-types/{tid}` | QT | `code?`, `description?`, `min_fine?`, `max_fine?`, `is_active?` | Loại lỗi sau khi sửa | 400 không có trường nào; 404; 409 trùng mã, đổi mã `NO_COMPULSORY_INSURANCE`, khung mới không chứa mức phạt của vi phạm đã thông báo; 422 |
| `GET /admin/cameras` | QT | | Danh sách `camera_id`, `code`, `location_name` | |
| `POST /admin/cameras` | QT | `code`, `location_name` | 201: camera | 409 trùng mã |
| `PATCH /admin/cameras/{cid}` | QT | `code?`, `location_name?` | Camera sau khi sửa | 400 không có trường nào; 404; 409 trùng mã |
| `POST /admin/insurers` | QT | `code`, `name` | 201: công ty bảo hiểm | 409 trùng mã hoặc tên |
| `PATCH /admin/insurers/{iid}` | QT | `code?`, `name?`, `is_active?` | Công ty sau khi sửa | 400 không có trường nào; 404; 409 trùng mã hoặc tên |
| `GET /admin/insurance-products` | QT | | Danh sách gói kèm `insurer`, `vehicle_type`, `usage_purpose`, `has_policies` | |
| `POST /admin/insurance-products` | QT | `insurer_id`, `vehicle_type_id`, `name`, `premium`, `term_months` (1–36), `liability_limit`, `includes_theft?` | 201: gói bảo hiểm | 400 công ty không tồn tại hoặc đã ngừng, loại xe không tồn tại; 409 công ty đã có gói cùng tên cho loại xe này |
| `PATCH /admin/insurance-products/{pid}` | QT | Các trường của `POST`, đều không bắt buộc, và `is_active?` | Gói sau khi sửa; giá mới chỉ áp dụng cho hợp đồng mua sau | 400 không có trường nào, công ty hoặc loại xe không hợp lệ; 404; 409 trùng, đổi công ty hoặc loại xe khi gói đã có hợp đồng |

## 12. Hệ thống

| API | Vai trò | Dữ liệu vào | Dữ liệu ra | Lỗi riêng |
|---|---|---|---|---|
| `GET /health` | Không cần đăng nhập | | `status` = `ok` | 503 mất kết nối CSDL |

## Ví dụ

```bash
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "bao.truong", "password": "Demo@123", "portal": "owner"}'

curl http://localhost:8000/api/violations/mine -H "Authorization: Bearer <access_token>"
```
