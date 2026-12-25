# Từ điển dữ liệu

Mô tả từng bảng và từng cột của CSDL sau `alembic upgrade head` (phiên bản `0005`): **18 bảng** và **1 view**. Hai bảng `audit_log` (migration 0002) và `attachments` (migration 0003) chỉ có từ Alembic, không có trong `schema.sql`.

Tên cột, kiểu, bắt buộc và khóa được lấy từ danh mục hệ thống của PostgreSQL trên CSDL đã migrate. Ý nghĩa viết theo `schema.sql` và các migration. Bảng `alembic_version` (một cột `version_num`, do Alembic quản lý) không đưa vào từ điển.

**Cách đọc**

- **Bắt buộc**: `Có` là `NOT NULL`, `Không` là cho phép `NULL`.
- **Khóa**: `PK` khóa chính; `FK → bảng.cột` khóa ngoại; `UQ` giá trị không trùng (kèm danh sách cột nếu là khóa duy nhất nhiều cột). Mọi khóa chính đều là cột `IDENTITY` tự sinh.
- Trạng thái là kiểu `ENUM` (xem mục cuối). Trạng thái "quá hạn" của vi phạm và "hết hạn" của hợp đồng không lưu mà suy ra từ `due_date` và `end_date`.
- Ràng buộc liên bảng viết bằng trigger. Khi vi phạm luật nghiệp vụ, trigger báo lỗi với mã SQLSTATE `23514` (`check_violation`).

Sơ đồ quan hệ giữa các bảng:

![ERD của hệ thống](erd.png)

## Mục lục

- **Người dùng và danh mục**: [roles](#roles), [insurers](#insurers), [users](#users), [vehicle_types](#vehicle_types), [violation_types](#violation_types), [cameras](#cameras)
- **Xe, chủ sở hữu và hồ sơ**: [vehicles](#vehicles), [ownership_history](#ownership_history), [registration_requests](#registration_requests), [vehicle_status_history](#vehicle_status_history), [attachments](#attachments)
- **Vi phạm và nộp phạt**: [violations](#violations), [payments](#payments)
- **Bảo hiểm**: [insurance_products](#insurance_products), [insurance_policies](#insurance_policies), [policy_payments](#policy_payments), [insurance_claims](#insurance_claims)
- **Hệ thống**: [audit_log](#audit_log)
- **View**: [v_vehicle_overview](#v_vehicle_overview)
- [Kiểu ENUM](#kiểu-enum)
- [Ràng buộc đặc biệt và trigger](#ràng-buộc-đặc-biệt-và-trigger)

## Bảng

### Nhóm: Người dùng và danh mục

#### roles

Vai trò của người dùng: chủ xe, cán bộ đăng ký, cán bộ xử lý vi phạm, nhân viên bảo hiểm, quản trị.

| Cột | Kiểu | Bắt buộc | Khóa | Ý nghĩa |
| --- | --- | --- | --- | --- |
| `role_id` | SMALLINT | Có | PK | Mã vai trò. |
| `code` | VARCHAR(30) | Có | UQ | Mã vai trò dùng trong chương trình (ví dụ `owner`, `registrar`, `admin`). |
| `name` | VARCHAR(100) | Có |  | Tên vai trò để hiển thị. |

#### insurers

Công ty bảo hiểm.

| Cột | Kiểu | Bắt buộc | Khóa | Ý nghĩa |
| --- | --- | --- | --- | --- |
| `insurer_id` | INT | Có | PK | Mã công ty bảo hiểm. |
| `code` | VARCHAR(30) | Có | UQ | Mã ngắn của công ty. |
| `name` | VARCHAR(150) | Có | UQ | Tên công ty. |
| `hotline` | VARCHAR(20) | Không |  | Số điện thoại đường dây nóng, có thể để trống. |
| `is_active` | BOOLEAN | Có |  | Công ty còn hoạt động hay không. Mặc định: `true`. |

#### users

Tài khoản của mọi người dùng: chủ xe, cán bộ, nhân viên bảo hiểm, quản trị.

| Cột | Kiểu | Bắt buộc | Khóa | Ý nghĩa |
| --- | --- | --- | --- | --- |
| `user_id` | BIGINT | Có | PK | Mã người dùng. |
| `role_id` | SMALLINT | Có | FK → `roles.role_id` | Vai trò của người dùng. |
| `insurer_id` | INT | Không | FK → `insurers.insurer_id` | Công ty bảo hiểm mà nhân viên thuộc về. Chỉ nhân viên bảo hiểm mới có giá trị, các vai trò khác phải để trống (do trigger kiểm tra). |
| `username` | VARCHAR(50) | Có | UQ | Tên đăng nhập. |
| `password_hash` | VARCHAR(255) | Có |  | Mật khẩu đã băm. Không lưu mật khẩu gốc. |
| `full_name` | VARCHAR(150) | Có |  | Họ tên đầy đủ. |
| `citizen_id` | VARCHAR(20) | Không | UQ | Số căn cước hoặc chứng minh nhân dân, gồm 9 đến 12 chữ số. Có thể trống (ví dụ tài khoản tổ chức). |
| `phone` | VARCHAR(20) | Không |  | Số điện thoại. |
| `email` | VARCHAR(150) | Không | UQ | Địa chỉ email. |
| `is_active` | BOOLEAN | Có |  | Tài khoản còn hoạt động. `false` là tài khoản bị khóa. Mặc định: `true`. |
| `created_at` | TIMESTAMPTZ | Có |  | Thời điểm tạo tài khoản. Mặc định: `now()`. |

- CHECK: `ck_users_citizen_format`

- Trigger: `trg_users_check_insurer`

#### vehicle_types

Loại xe và mục đích sử dụng.

| Cột | Kiểu | Bắt buộc | Khóa | Ý nghĩa |
| --- | --- | --- | --- | --- |
| `vehicle_type_id` | SMALLINT | Có | PK | Mã loại xe. |
| `name` | VARCHAR(100) | Có | UQ (name, usage_purpose) | Tên loại xe. |
| `usage_purpose` | VARCHAR(50) | Có | UQ (name, usage_purpose) | Công năng, mục đích sử dụng. Cặp (tên, công năng) không trùng nhau. |

#### violation_types

Danh mục lỗi vi phạm và khung mức phạt.

| Cột | Kiểu | Bắt buộc | Khóa | Ý nghĩa |
| --- | --- | --- | --- | --- |
| `violation_type_id` | INT | Có | PK | Mã loại lỗi. |
| `code` | VARCHAR(40) | Có | UQ | Mã lỗi (ví dụ `RED_LIGHT_CAR`). |
| `description` | VARCHAR(300) | Có |  | Mô tả lỗi vi phạm. |
| `min_fine` | NUMERIC(12,0) | Có |  | Mức phạt tối thiểu (đồng). |
| `max_fine` | NUMERIC(12,0) | Có |  | Mức phạt tối đa (đồng), không nhỏ hơn mức tối thiểu. |
| `is_active` | BOOLEAN | Có |  | Lỗi còn được áp dụng. Mặc định: `true`. |

- CHECK: `ck_violation_types_fine`

#### cameras

Camera phạt nguội.

| Cột | Kiểu | Bắt buộc | Khóa | Ý nghĩa |
| --- | --- | --- | --- | --- |
| `camera_id` | INT | Có | PK | Mã camera. |
| `code` | VARCHAR(30) | Có | UQ | Mã camera. |
| `location_name` | VARCHAR(200) | Có |  | Vị trí lắp đặt. |

### Nhóm: Xe, chủ sở hữu và hồ sơ

#### vehicles

Phương tiện đã đăng ký.

| Cột | Kiểu | Bắt buộc | Khóa | Ý nghĩa |
| --- | --- | --- | --- | --- |
| `vehicle_id` | BIGINT | Có | PK | Mã xe. |
| `plate_number` | VARCHAR(15) | Có | UQ | Biển số xe, viết hoa và không thừa khoảng trắng. |
| `chassis_number` | VARCHAR(30) | Có | UQ | Số khung. |
| `engine_number` | VARCHAR(30) | Có | UQ | Số máy. |
| `manufacture_year` | SMALLINT | Có |  | Năm sản xuất, từ 1950 đến 2100. |
| `vehicle_type_id` | SMALLINT | Có | FK → `vehicle_types.vehicle_type_id` | Loại xe. |
| `status` | vehicle_status | Có |  | Trạng thái xe: `normal` bình thường, `stolen` báo mất, `revoked` đã thu hồi (trạng thái cuối). Mặc định: `'normal'`. |
| `created_at` | TIMESTAMPTZ | Có |  | Thời điểm xe được ghi vào hệ thống. Mặc định: `now()`. |

- CHECK: `ck_vehicles_plate`, `ck_vehicles_year`

- Trigger: `trg_vehicles_transitions`

#### ownership_history

Lịch sử chủ sở hữu của từng xe. Các khoảng sở hữu của một xe không được chồng nhau, và mỗi xe chỉ có một chủ hiện hành.

| Cột | Kiểu | Bắt buộc | Khóa | Ý nghĩa |
| --- | --- | --- | --- | --- |
| `ownership_id` | BIGINT | Có | PK | Mã bản ghi sở hữu. |
| `vehicle_id` | BIGINT | Có | FK → `vehicles.vehicle_id` | Xe được sở hữu. |
| `owner_id` | BIGINT | Có | FK → `users.user_id` | Chủ xe. |
| `valid_from` | TIMESTAMPTZ | Có |  | Thời điểm bắt đầu sở hữu. |
| `valid_to` | TIMESTAMPTZ | Không |  | Thời điểm kết thúc sở hữu. `NULL` nghĩa là chủ hiện hành. |

- UNIQUE bán phần: `uq_ownership_one_current`

- EXCLUDE: `ex_ownership_no_overlap`

- CHECK: `ck_ownership_range`

#### registration_requests

Hồ sơ đăng ký xe mới và hồ sơ sang tên.

| Cột | Kiểu | Bắt buộc | Khóa | Ý nghĩa |
| --- | --- | --- | --- | --- |
| `request_id` | BIGINT | Có | PK | Mã hồ sơ. |
| `request_type` | request_type | Có |  | Loại hồ sơ: `new_registration` đăng ký mới, `transfer` sang tên. |
| `status` | request_status | Có |  | Trạng thái hồ sơ: chờ xác nhận, chờ duyệt, cần bổ sung, đã duyệt, từ chối, đã hủy. |
| `vehicle_id` | BIGINT | Không | FK → `vehicles.vehicle_id` | Xe liên quan. Sang tên bắt buộc có; đăng ký mới thì gán khi duyệt. |
| `requester_id` | BIGINT | Có | FK → `users.user_id` | Người gửi hồ sơ (bên bán nếu là sang tên). |
| `buyer_id` | BIGINT | Không | FK → `users.user_id` | Bên mua. Chỉ dùng cho sang tên. |
| `declared_vehicle_type_id` | SMALLINT | Không | FK → `vehicle_types.vehicle_type_id` | Loại xe khai báo. Chỉ dùng cho đăng ký mới. |
| `declared_chassis_number` | VARCHAR(30) | Không |  | Số khung khai báo (đăng ký mới). |
| `declared_engine_number` | VARCHAR(30) | Không |  | Số máy khai báo (đăng ký mới). |
| `declared_manufacture_year` | SMALLINT | Không |  | Năm sản xuất khai báo (đăng ký mới). |
| `reviewer_id` | BIGINT | Không | FK → `users.user_id` | Cán bộ đăng ký duyệt hồ sơ. Bắt buộc khi hồ sơ đã duyệt hoặc bị từ chối. |
| `review_note` | VARCHAR(500) | Không |  | Ghi chú của cán bộ. Bắt buộc khi từ chối hoặc yêu cầu bổ sung. |
| `cancel_reason` | VARCHAR(500) | Không |  | Lý do hủy. Bắt buộc khi hồ sơ bị hủy. |
| `submitted_at` | TIMESTAMPTZ | Có |  | Thời điểm gửi hồ sơ. Mặc định: `now()`. |
| `updated_at` | TIMESTAMPTZ | Có |  | Thời điểm cập nhật gần nhất (tự cập nhật). Mặc định: `now()`. |

- UNIQUE bán phần: `uq_req_one_open_per_vehicle`, `uq_req_open_new_chassis`, `uq_req_open_new_engine`

- CHECK: `ck_req_approved_new_has_vehicle`, `ck_req_cancel_reason`, `ck_req_confirm_only_transfer`, `ck_req_new_fields`, `ck_req_note`, `ck_req_reviewer`, `ck_req_transfer_fields`

- Trigger: `trg_requests_before_approve`, `trg_requests_before_insert`, `trg_requests_touch`, `trg_requests_transitions`

#### vehicle_status_history

Nhật ký thay đổi trạng thái của xe (đăng ký, sang tên, báo mất, tìm thấy, thu hồi).

| Cột | Kiểu | Bắt buộc | Khóa | Ý nghĩa |
| --- | --- | --- | --- | --- |
| `history_id` | BIGINT | Có | PK | Mã bản ghi. |
| `vehicle_id` | BIGINT | Có | FK → `vehicles.vehicle_id` | Xe liên quan. |
| `event_type` | vehicle_event | Có |  | Loại sự kiện: `registered`, `ownership_transferred`, `reported_stolen`, `found`, `revoked`. |
| `old_status` | vehicle_status | Không |  | Trạng thái xe trước sự kiện. Trống khi đăng ký mới. |
| `new_status` | vehicle_status | Có |  | Trạng thái xe sau sự kiện. |
| `reason` | VARCHAR(500) | Không |  | Lý do. |
| `actor_id` | BIGINT | Không | FK → `users.user_id` | Người thực hiện. |
| `request_id` | BIGINT | Không | FK → `registration_requests.request_id` | Hồ sơ đăng ký hoặc sang tên liên quan, nếu có. |
| `claim_id` | BIGINT | Không | FK → `insurance_claims.claim_id` | Yêu cầu bồi thường liên quan (ví dụ báo mất do mất cắp), nếu có. |
| `changed_at` | TIMESTAMPTZ | Có |  | Thời điểm thay đổi. Mặc định: `now()`. |

- CHECK: `ck_vsh_event_shape`

#### attachments

Siêu dữ liệu của tệp đính kèm. Nội dung tệp lưu trên đĩa, bảng chỉ giữ thông tin mô tả. Mỗi tệp thuộc đúng một hồ sơ hoặc đúng một yêu cầu bồi thường.

| Cột | Kiểu | Bắt buộc | Khóa | Ý nghĩa |
| --- | --- | --- | --- | --- |
| `attachment_id` | BIGINT | Có | PK | Mã tệp đính kèm. |
| `request_id` | BIGINT | Không | FK → `registration_requests.request_id` | Hồ sơ đăng ký hoặc sang tên mà tệp thuộc về. |
| `claim_id` | BIGINT | Không | FK → `insurance_claims.claim_id` | Yêu cầu bồi thường mà tệp thuộc về. Phải có đúng một trong hai cột `request_id`, `claim_id`. |
| `uploaded_by` | BIGINT | Có | FK → `users.user_id` | Người tải lên. |
| `original_name` | VARCHAR(255) | Có |  | Tên tệp gốc. |
| `content_type` | VARCHAR(100) | Có |  | Kiểu nội dung (MIME). |
| `size_bytes` | INT | Có |  | Kích thước tệp tính bằng byte, lớn hơn 0. |
| `storage_name` | VARCHAR(64) | Có | UQ | Tên tệp lưu trên đĩa, không trùng nhau. |
| `created_at` | TIMESTAMPTZ | Có |  | Thời điểm tải lên. Mặc định: `now()`. |

- CHECK: `ck_attach_one_parent`, `ck_attach_size`

### Nhóm: Vi phạm và nộp phạt

#### violations

Vi phạm do camera phạt nguội ghi nhận, từ lúc ghi nhận đến lúc nộp phạt.

| Cột | Kiểu | Bắt buộc | Khóa | Ý nghĩa |
| --- | --- | --- | --- | --- |
| `violation_id` | BIGINT | Có | PK | Mã vi phạm. |
| `vehicle_id` | BIGINT | Không | FK → `vehicles.vehicle_id` | Xe vi phạm. Trống nếu biển số không khớp xe nào. |
| `plate_number_captured` | VARCHAR(15) | Có |  | Biển số camera đọc được. |
| `liable_owner_id` | BIGINT | Không | FK → `users.user_id` | Chủ xe tại thời điểm vi phạm, tức người chịu phạt. |
| `violation_type_id` | INT | Có | FK → `violation_types.violation_type_id` | Loại lỗi vi phạm. |
| `camera_id` | INT | Có | FK → `cameras.camera_id` | Camera ghi nhận. |
| `occurred_at` | TIMESTAMPTZ | Có |  | Thời điểm xảy ra vi phạm. |
| `status` | violation_status | Có |  | Trạng thái: `recorded` mới ghi nhận, `verified` đã xác minh, `notified` đã thông báo, `paid` đã nộp, `cancelled` đã hủy. "Quá hạn" suy ra từ `due_date`. Mặc định: `'recorded'`. |
| `fine_amount` | NUMERIC(12,0) | Không |  | Mức phạt (đồng), chốt khi lập quyết định và nằm trong khung của loại lỗi. |
| `decision_number` | VARCHAR(40) | Không | UQ | Số quyết định xử phạt. |
| `due_date` | DATE | Không |  | Hạn nộp phạt. |
| `handled_by` | BIGINT | Không | FK → `users.user_id` | Cán bộ xử lý vi phạm. |
| `verified_at` | TIMESTAMPTZ | Không |  | Thời điểm xác minh. |
| `notified_at` | TIMESTAMPTZ | Không |  | Thời điểm thông báo cho chủ xe. |
| `cancelled_reason` | VARCHAR(500) | Không |  | Lý do hủy. Bắt buộc khi vi phạm bị hủy. |
| `created_at` | TIMESTAMPTZ | Có |  | Thời điểm tạo bản ghi. Mặc định: `now()`. |
| `updated_at` | TIMESTAMPTZ | Có |  | Thời điểm cập nhật gần nhất (tự cập nhật). Mặc định: `now()`. |

- CHECK: `ck_vio_cancel_reason`, `ck_vio_fine_nonneg`, `ck_vio_notice_fields`, `ck_vio_owner_needs_vehicle`, `ck_vio_owner_required`, `ck_vio_vehicle_required`

- Trigger: `trg_violations_checks`, `trg_violations_touch`, `trg_violations_transitions`

#### payments

Giao dịch nộp phạt. Mỗi vi phạm tối đa một giao dịch thành công.

| Cột | Kiểu | Bắt buộc | Khóa | Ý nghĩa |
| --- | --- | --- | --- | --- |
| `payment_id` | BIGINT | Có | PK | Mã giao dịch. |
| `violation_id` | BIGINT | Có | FK → `violations.violation_id` | Vi phạm được nộp phạt. |
| `paid_by` | BIGINT | Có | FK → `users.user_id` | Người nộp. |
| `fine_amount` | NUMERIC(12,0) | Có |  | Tiền phạt (đồng), phải khớp quyết định xử phạt. |
| `late_fee` | NUMERIC(12,0) | Có |  | Phí chậm nộp (đồng). Mặc định: `0`. |
| `total_amount` | NUMERIC(12,0) | Không |  | Tổng tiền = tiền phạt + phí chậm nộp (cột sinh tự động). |
| `status` | txn_status | Có |  | Kết quả giao dịch: `success` hoặc `failed`. |
| `gateway_ref` | VARCHAR(64) | Có | UQ | Mã giao dịch của cổng thanh toán mô phỏng. |
| `created_at` | TIMESTAMPTZ | Có |  | Thời điểm tạo giao dịch. Mặc định: `now()`. |
| `paid_at` | TIMESTAMPTZ | Không |  | Thời điểm thanh toán thành công. Chỉ có giá trị khi `status` là `success`. |

- UNIQUE bán phần: `uq_payment_one_success`

- CHECK: `ck_pay_amounts`, `ck_pay_paid_at`

- Trigger: `trg_payments_before_insert`

### Nhóm: Bảo hiểm

#### insurance_products

Gói bảo hiểm do công ty bảo hiểm cung cấp theo loại xe.

| Cột | Kiểu | Bắt buộc | Khóa | Ý nghĩa |
| --- | --- | --- | --- | --- |
| `product_id` | INT | Có | PK | Mã gói. |
| `insurer_id` | INT | Có | FK → `insurers.insurer_id`; UQ (insurer_id, vehicle_type_id, name) | Công ty cung cấp. |
| `vehicle_type_id` | SMALLINT | Có | FK → `vehicle_types.vehicle_type_id`; UQ (insurer_id, vehicle_type_id, name) | Loại xe áp dụng. |
| `name` | VARCHAR(150) | Có | UQ (insurer_id, vehicle_type_id, name) | Tên gói. |
| `premium` | NUMERIC(12,0) | Có |  | Phí bảo hiểm (đồng). |
| `term_months` | SMALLINT | Có |  | Thời hạn bảo hiểm (tháng), từ 1 đến 36. |
| `liability_limit` | NUMERIC(14,0) | Có |  | Hạn mức bồi thường tổng theo hợp đồng (đồng). |
| `includes_theft` | BOOLEAN | Có |  | Gói có quyền lợi mất cắp hay không. Mặc định: `false`. |
| `is_active` | BOOLEAN | Có |  | Gói còn được bán. Mặc định: `true`. |

- CHECK: `ck_products_values`

#### insurance_policies

Hợp đồng bảo hiểm của xe. Các hợp đồng hiệu lực của một xe không được chồng khoảng ngày.

| Cột | Kiểu | Bắt buộc | Khóa | Ý nghĩa |
| --- | --- | --- | --- | --- |
| `policy_id` | BIGINT | Có | PK | Mã hợp đồng. |
| `certificate_code` | VARCHAR(40) | Không | UQ | Mã giấy chứng nhận, sinh khi hợp đồng có hiệu lực. |
| `vehicle_id` | BIGINT | Có | FK → `vehicles.vehicle_id` | Xe được bảo hiểm. |
| `product_id` | INT | Có | FK → `insurance_products.product_id` | Gói bảo hiểm đã mua. |
| `buyer_id` | BIGINT | Có | FK → `users.user_id` | Người mua, phải là chủ hiện hành. |
| `start_date` | DATE | Có |  | Ngày bắt đầu hiệu lực. |
| `end_date` | DATE | Có |  | Ngày hết hạn (đã gồm ngày cuối), tự suy ra từ thời hạn của gói. |
| `premium` | NUMERIC(12,0) | Có |  | Phí, sao chép từ gói tại lúc mua. |
| `liability_limit` | NUMERIC(14,0) | Có |  | Hạn mức, sao chép từ gói. |
| `includes_theft` | BOOLEAN | Có |  | Quyền lợi mất cắp, sao chép từ gói. |
| `status` | policy_status | Có |  | Trạng thái: `pending_payment` chờ thanh toán, `active` hiệu lực, `cancelled` đã hủy. "Hết hạn" suy ra từ `end_date`. Mặc định: `'pending_payment'`. |
| `created_at` | TIMESTAMPTZ | Có |  | Thời điểm tạo hợp đồng. Mặc định: `now()`. |
| `cancelled_at` | TIMESTAMPTZ | Không |  | Thời điểm hủy. Có giá trị khi hợp đồng bị hủy. |

- UNIQUE bán phần: `uq_policy_one_pending`

- EXCLUDE: `ex_policy_no_overlap`

- CHECK: `ck_policy_active_cert`, `ck_policy_cancelled`, `ck_policy_dates`, `ck_policy_values`

- Trigger: `trg_policies_before_insert`, `trg_policies_before_update`, `trg_policies_transitions`

#### policy_payments

Giao dịch thanh toán phí bảo hiểm. Mỗi hợp đồng tối đa một giao dịch thành công.

| Cột | Kiểu | Bắt buộc | Khóa | Ý nghĩa |
| --- | --- | --- | --- | --- |
| `policy_payment_id` | BIGINT | Có | PK | Mã giao dịch. |
| `policy_id` | BIGINT | Có | FK → `insurance_policies.policy_id` | Hợp đồng được thanh toán. |
| `paid_by` | BIGINT | Có | FK → `users.user_id` | Người thanh toán. |
| `amount` | NUMERIC(12,0) | Có |  | Số tiền (đồng), lớn hơn 0 và bằng phí của hợp đồng. |
| `status` | txn_status | Có |  | Kết quả giao dịch: `success` hoặc `failed`. |
| `gateway_ref` | VARCHAR(64) | Có | UQ | Mã giao dịch của cổng thanh toán mô phỏng. |
| `created_at` | TIMESTAMPTZ | Có |  | Thời điểm tạo giao dịch. Mặc định: `now()`. |
| `paid_at` | TIMESTAMPTZ | Không |  | Thời điểm thanh toán thành công. Chỉ có giá trị khi `status` là `success`. |

- UNIQUE bán phần: `uq_policy_payment_one_success`

- CHECK: `ck_polpay_amount`, `ck_polpay_paid_at`

- Trigger: `trg_policy_payments_before_insert`

#### insurance_claims

Yêu cầu bồi thường (tai nạn hoặc mất cắp) theo hợp đồng bảo hiểm.

| Cột | Kiểu | Bắt buộc | Khóa | Ý nghĩa |
| --- | --- | --- | --- | --- |
| `claim_id` | BIGINT | Có | PK | Mã yêu cầu. |
| `policy_id` | BIGINT | Có | FK → `insurance_policies.policy_id` | Hợp đồng bị yêu cầu bồi thường. |
| `claim_type` | claim_type | Có |  | Loại yêu cầu: `accident` tai nạn, `theft` mất cắp. |
| `claimant_id` | BIGINT | Có | FK → `users.user_id` | Người yêu cầu, phải là chủ xe tại thời điểm xảy ra sự kiện. |
| `event_time` | TIMESTAMPTZ | Có |  | Thời điểm xảy ra sự kiện. |
| `event_location` | VARCHAR(300) | Có |  | Địa điểm xảy ra sự kiện. |
| `description` | VARCHAR(1000) | Không |  | Mô tả sự việc. |
| `requested_amount` | NUMERIC(14,0) | Có |  | Số tiền yêu cầu (đồng), lớn hơn 0. |
| `approved_amount` | NUMERIC(14,0) | Không |  | Số tiền được duyệt (đồng), không vượt số tiền yêu cầu. Cố định sau khi duyệt. |
| `status` | claim_status | Có |  | Trạng thái: chờ thẩm định, cần bổ sung, đã duyệt, từ chối, đã chi trả, đã hủy. Mặc định: `'pending_review'`. |
| `reviewer_id` | BIGINT | Không | FK → `users.user_id` | Nhân viên bảo hiểm thẩm định, thuộc đúng công ty bảo hiểm của hợp đồng. |
| `review_note` | VARCHAR(500) | Không |  | Ghi chú thẩm định. Bắt buộc khi từ chối hoặc yêu cầu bổ sung. |
| `cancel_reason` | VARCHAR(500) | Không |  | Lý do hủy. Bắt buộc khi bị hủy. |
| `paid_at` | TIMESTAMPTZ | Không |  | Thời điểm chi trả. Chỉ có giá trị khi `status` là `paid`. |
| `created_at` | TIMESTAMPTZ | Có |  | Thời điểm tạo yêu cầu. Mặc định: `now()`. |
| `updated_at` | TIMESTAMPTZ | Có |  | Thời điểm cập nhật gần nhất (tự cập nhật). Mặc định: `now()`. |

- UNIQUE bán phần: `uq_claim_one_open_theft`

- CHECK: `ck_claim_amounts`, `ck_claim_approved`, `ck_claim_cancel_reason`, `ck_claim_paid`, `ck_claim_reviewed`

- Trigger: `trg_claims_before_insert`, `trg_claims_before_update`, `trg_claims_touch`, `trg_claims_transitions`

### Nhóm: Hệ thống

#### audit_log

Nhật ký thao tác của cán bộ và quản trị: ai làm gì, lúc nào, trên đối tượng nào. Bảng này thêm bởi migration 0002.

| Cột | Kiểu | Bắt buộc | Khóa | Ý nghĩa |
| --- | --- | --- | --- | --- |
| `audit_id` | BIGINT | Có | PK | Mã bản ghi nhật ký. |
| `actor_id` | BIGINT | Không | FK → `users.user_id` | Người thực hiện thao tác. |
| `action` | VARCHAR(60) | Có |  | Tên thao tác (ví dụ `request.approve`, `claim.paid`, `user.deactivate`). |
| `entity_type` | VARCHAR(40) | Có |  | Loại đối tượng bị tác động. |
| `entity_id` | BIGINT | Không |  | Mã đối tượng bị tác động. |
| `detail` | JSONB | Có |  | Chi tiết thao tác, dạng JSON. Mặc định: `'{}'`. |
| `created_at` | TIMESTAMPTZ | Có |  | Thời điểm thao tác. Mặc định: `now()`. |

### View

#### v_vehicle_overview

Tình trạng tổng hợp của từng xe: chủ hiện hành, bảo hiểm, vi phạm chưa nộp, hồ sơ đang xử lý. Thêm bởi migration 0004.

| Cột | Kiểu | Ý nghĩa |
| --- | --- | --- |
| `vehicle_id` | BIGINT | Mã xe. |
| `plate_number` | VARCHAR(15) | Biển số xe. |
| `vehicle_type` | VARCHAR(100) | Tên loại xe. |
| `manufacture_year` | SMALLINT | Năm sản xuất. |
| `vehicle_status` | vehicle_status | Trạng thái xe. |
| `owner_id` | BIGINT | Mã chủ hiện hành. |
| `owner_name` | VARCHAR(150) | Họ tên chủ hiện hành. |
| `insurance_end_date` | DATE | Ngày hết hạn xa nhất của các hợp đồng đang hiệu lực. Trống nếu không có. |
| `insurance_status` | TEXT | Tình trạng bảo hiểm: `none` chưa có, `expired` đã hết hạn, `expiring_30d` sắp hết hạn trong 30 ngày, `valid` còn hiệu lực. |
| `unpaid_count` | BIGINT | Số vi phạm chưa nộp phạt (đã xác minh hoặc đã thông báo). |
| `unpaid_amount` | NUMERIC | Tổng tiền phạt chưa nộp (đồng). |
| `overdue_count` | BIGINT | Số vi phạm đã thông báo và quá hạn nộp. |
| `open_requests` | BIGINT | Số hồ sơ đang xử lý của xe. |

## Kiểu ENUM

| Kiểu | Giá trị | Nhãn tiếng Việt |
| --- | --- | --- |
| `claim_status` | `pending_review` | Chờ thẩm định |
| `claim_status` | `needs_more_info` | Cần bổ sung |
| `claim_status` | `approved` | Đã duyệt |
| `claim_status` | `rejected` | Từ chối |
| `claim_status` | `paid` | Đã chi trả |
| `claim_status` | `cancelled` | Đã hủy |
| `claim_type` | `accident` | Tai nạn |
| `claim_type` | `theft` | Mất cắp |
| `policy_status` | `pending_payment` | Chờ thanh toán |
| `policy_status` | `active` | Hiệu lực |
| `policy_status` | `cancelled` | Đã hủy |
| `request_status` | `pending_confirmation` | Chờ xác nhận (bên mua) |
| `request_status` | `pending_approval` | Chờ duyệt |
| `request_status` | `needs_more_info` | Cần bổ sung |
| `request_status` | `approved` | Đã duyệt |
| `request_status` | `rejected` | Từ chối |
| `request_status` | `cancelled` | Đã hủy |
| `request_type` | `new_registration` | Đăng ký mới |
| `request_type` | `transfer` | Sang tên |
| `txn_status` | `success` | Thành công |
| `txn_status` | `failed` | Thất bại |
| `vehicle_event` | `registered` | Đăng ký mới |
| `vehicle_event` | `ownership_transferred` | Sang tên |
| `vehicle_event` | `reported_stolen` | Báo mất |
| `vehicle_event` | `found` | Tìm thấy |
| `vehicle_event` | `revoked` | Thu hồi |
| `vehicle_status` | `normal` | Bình thường |
| `vehicle_status` | `stolen` | Báo mất |
| `vehicle_status` | `revoked` | Đã thu hồi (cuối) |
| `violation_status` | `recorded` | Mới ghi nhận |
| `violation_status` | `verified` | Đã xác minh |
| `violation_status` | `notified` | Đã thông báo |
| `violation_status` | `paid` | Đã nộp phạt |
| `violation_status` | `cancelled` | Đã hủy |

## Ràng buộc đặc biệt và trigger

Các ràng buộc dưới đây đều có ca thử hợp lệ và ca bị từ chối trong [`docs/evidence/03-constraints-tests.md`](../evidence/03-constraints-tests.md).

### UNIQUE bán phần (chỉ áp dụng cho một tập con dòng)

| Bảng | Tên | Cột | Điều kiện | Ý nghĩa |
| --- | --- | --- | --- | --- |
| insurance_claims | `uq_claim_one_open_theft` | policy_id | `((claim_type = 'theft') AND (status IN (('pending_review', 'needs_more_info', 'approved'))))` | Mỗi hợp đồng tối đa một yêu cầu mất cắp đang mở. |
| insurance_policies | `uq_policy_one_pending` | vehicle_id | `(status = 'pending_payment')` | Mỗi xe tối đa một hợp đồng đang chờ thanh toán. |
| ownership_history | `uq_ownership_one_current` | vehicle_id | `(valid_to IS NULL)` | Mỗi xe chỉ có một chủ hiện hành (`valid_to` là `NULL`). |
| payments | `uq_payment_one_success` | violation_id | `(status = 'success')` | Mỗi vi phạm tối đa một giao dịch nộp phạt thành công. |
| policy_payments | `uq_policy_payment_one_success` | policy_id | `(status = 'success')` | Mỗi hợp đồng tối đa một giao dịch phí thành công. |
| registration_requests | `uq_req_one_open_per_vehicle` | vehicle_id | `((vehicle_id IS NOT NULL) AND (status IN (('pending_confirmation', 'pending_approval', 'needs_more_info'))))` | Mỗi xe tối đa một hồ sơ đang mở. |
| registration_requests | `uq_req_open_new_chassis` | declared_chassis_number | `((request_type = 'new_registration') AND (status IN (('pending_approval', 'needs_more_info'))))` | Hai hồ sơ đăng ký mới đang mở không được cùng số khung. |
| registration_requests | `uq_req_open_new_engine` | declared_engine_number | `((request_type = 'new_registration') AND (status IN (('pending_approval', 'needs_more_info'))))` | Hai hồ sơ đăng ký mới đang mở không được cùng số máy. |

### EXCLUDE (loại trừ chồng lấn)

| Bảng | Tên | Ý nghĩa |
| --- | --- | --- |
| insurance_policies | `ex_policy_no_overlap` | Các hợp đồng đang hiệu lực của một xe không chồng khoảng ngày. |
| ownership_history | `ex_ownership_no_overlap` | Các khoảng sở hữu của một xe không chồng lấn nhau. |

### Trigger

| Bảng | Tên | Làm gì |
| --- | --- | --- |
| insurance_claims | `trg_claims_before_insert` | Tạo yêu cầu: hợp đồng đang hiệu lực, sự kiện nằm trong hiệu lực và không ở tương lai, người yêu cầu là chủ xe lúc xảy ra sự kiện; mất cắp cần quyền lợi mất cắp. |
| insurance_claims | `trg_claims_before_update` | Thẩm định: người duyệt thuộc đúng công ty bảo hiểm, số tiền đã duyệt cố định, tổng đã duyệt không vượt hạn mức hợp đồng. |
| insurance_claims | `trg_claims_touch` | Tự cập nhật `updated_at` của yêu cầu bồi thường. |
| insurance_claims | `trg_claims_transitions` | Chỉ cho các bước đổi trạng thái yêu cầu bồi thường hợp lệ. |
| insurance_policies | `trg_policies_before_insert` | Tạo hợp đồng: gói đúng loại xe, xe bình thường, người mua là chủ hiện hành; sao chép phí, hạn mức, quyền lợi từ gói và tự tính ngày hết hạn. |
| insurance_policies | `trg_policies_before_update` | Kích hoạt hợp đồng phải có giao dịch phí thành công; tự sinh mã giấy chứng nhận. |
| insurance_policies | `trg_policies_transitions` | Chỉ cho các bước đổi trạng thái hợp đồng hợp lệ. |
| payments | `trg_payments_before_insert` | Chỉ nộp phạt được khi vi phạm ở trạng thái Đã thông báo và số tiền phạt khớp quyết định. |
| policy_payments | `trg_policy_payments_before_insert` | Chỉ thanh toán khi hợp đồng đang Chờ thanh toán và số tiền bằng phí đã chốt. |
| registration_requests | `trg_requests_before_approve` | Kiểm tra lại lúc duyệt sang tên: xe phải bình thường và chủ xe không còn phạt chưa nộp. |
| registration_requests | `trg_requests_before_insert` | Hồ sơ sang tên phải bắt đầu ở Chờ xác nhận và do chủ hiện hành gửi; hồ sơ đăng ký mới bắt đầu ở Chờ duyệt. |
| registration_requests | `trg_requests_touch` | Tự cập nhật `updated_at` của hồ sơ. |
| registration_requests | `trg_requests_transitions` | Chỉ cho các bước đổi trạng thái hồ sơ hợp lệ. |
| users | `trg_users_check_insurer` | Chỉ nhân viên bảo hiểm mới thuộc công ty bảo hiểm, và bắt buộc phải thuộc một công ty. |
| vehicles | `trg_vehicles_transitions` | Chỉ cho các bước đổi trạng thái xe: bình thường sang báo mất; báo mất sang bình thường hoặc thu hồi. |
| violations | `trg_violations_checks` | Người chịu phạt phải là chủ xe tại thời điểm vi phạm; mức phạt nằm trong khung của loại lỗi; chỉ chuyển sang Đã nộp khi có giao dịch thành công. |
| violations | `trg_violations_touch` | Tự cập nhật `updated_at` của vi phạm. |
| violations | `trg_violations_transitions` | Chỉ cho các bước đổi trạng thái vi phạm hợp lệ. |

### CHECK

Có 35 ràng buộc `CHECK` ở 13 bảng. Tên từng ràng buộc ghi ở cuối mục mỗi bảng ở trên.
