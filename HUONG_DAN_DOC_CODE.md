# Hướng dẫn đọc code

Tài liệu này chỉ ra **nên đọc file nào trước** trong ba phần `database/`, `backend/` và `frontend/`, cùng **mục đích** của từng file.

Mỗi bảng có hai cột thứ tự:

- **Đọc**: thứ tự nên đọc, đi từ nền tảng lên tầng trên.
- **Thêm**: file được thêm vào repo trong commit nào, theo `git log --diff-filter=A`. Đây là lần xuất hiện đầu tiên của file trong lịch sử.

Các commit được nhắc tới, theo thứ tự thời gian:

| Mã | Commit | Ngày | Người | Nội dung |
|---|---|---|---|---|
| C1 | `dce0935` | 2026-10-29 | Khánh | Dựng khung thư mục project |
| C2 | `5280d9a` | 2026-10-31 | Khánh | `schema.sql` |
| C3 | `72e718c` | 2026-10-31 | Khánh | `seed.sql` |
| C4 | `070217c` | 2026-11-07 | Hải | Demo giao diện frontend |
| C5 | `bff8c3a` | 2026-11-08 | Khánh | Khung endpoint backend |
| C6 | `180ba90` | 2026-11-21 | Huế | Backend ver1 |
| C7 | `f15a51f` | 2026-11-24 | Huế | Frontend phía chủ xe, migration, đính kèm |
| C8 | `a35e58d` | 2026-11-26 | Khánh | Dọn thư mục, `frontend/.dockerignore` |
| C9 | `cc9cf53` | 2026-11-28 | Khánh | Frontend phía quản lý |

> Các file `.gitkeep` và `package-lock.json` được bỏ qua. `backend/app/endpoints.py` đang chờ xóa (bản cũ, không file nào import), nên không cần đọc.

---

## 1. Database (`database/`)

**Ý tưởng:** đọc **lược đồ** trước, rồi tới **dữ liệu mẫu**, cuối cùng là **cách triển khai lược đồ** (migration).

| Đọc | File | Thêm | Mục đích |
|---|---|---|---|
| 1 | `schema.dbml` | C1 | Sơ đồ ERD dạng chữ, dán vào dbdiagram.io để xem quan hệ giữa các bảng. Nên xem đầu tiên để có bức tranh tổng thể. |
| 2 | `schema.sql` | C2 | **Nguồn sự thật** của CSDL: 16 bảng, ENUM, CHECK, UNIQUE một phần, EXCLUDE (chống trùng thời gian), các hàm/trigger plpgsql như `fn_rule_fail`, `fn_owner_at` và `fn_enforce_status_transitions`. Phần lớn luật nghiệp vụ nằm ở đây. |
| 3 | `seed.sql` | C3 | Dữ liệu danh mục (vai trò, loại xe, loại vi phạm, hãng bảo hiểm…) và dữ liệu demo cho ba nghiệp vụ. |
| 4 | `migrations/README.md` | C7 | Giải thích cách chạy Alembic. |
| 5 | `alembic.ini`, `migrations/env.py`, `migrations/script.py.mako` | C7 | Cấu hình Alembic: kết nối DB qua biến môi trường và mẫu sinh file migration mới. |
| 6 | `migrations/versions/0001_baseline.py` | C7 | Nạp `schema.sql` nếu DB còn trống (chưa có bảng `users`). |
| 7 | `migrations/versions/0002_audit_log.py` | C7 | Thêm bảng `audit_log`, ghi lại thao tác của cán bộ và admin. |
| 8 | `migrations/versions/0003_attachments.py` | C7 | Thêm bảng `attachments` cho file đính kèm của hồ sơ. |
| 9 | `requirements-migrations.txt`, `Dockerfile.migrate` | C7 | Image Docker chạy `alembic upgrade head` trước khi backend khởi động. |
| 10 | `queries/README.md`, `indexes/README.md`, `generator/README.md`, `generator/requirements.txt` | C1 | Chỗ giữ sẵn cho yêu cầu môn học (≥8 truy vấn, 2 index kèm EXPLAIN, bộ sinh dữ liệu lớn). **Chưa có nội dung.** |

---

## 2. Backend (`backend/`)

**Ý tưởng:** đọc từ **điểm vào**, rồi **hạ tầng** (cấu hình, DB, bảo mật), tới **schema đầu vào**, **service** (logic) và **router** (API). Cuối cùng đọc test để thấy cách dùng.

Luồng một request: `main.py` → `routers/*` (kiểm tra quyền bằng `need()`, validate bằng `schemas/*`) → `services/*` (SQL thuần trong `tx()`) → PostgreSQL (trigger kiểm tra luật).

### 2.1 Chạy và cấu hình

| Đọc | File | Thêm | Mục đích |
|---|---|---|---|
| 1 | `requirements.txt`, `requirements-dev.txt` | C6 | Thư viện dùng: FastAPI, psycopg3, PyJWT, bcrypt; bản dev có thêm pytest. |
| 2 | `.env.example` | C6 | Các biến môi trường cần có (`DATABASE_URL`, `JWT_SECRET`…). Chỉ cần chép thành `.env` khi chạy backend riêng; chạy bằng docker compose thì dùng `.env` ở thư mục gốc. |
| 3 | `Dockerfile`, `.dockerignore` | C6 | Đóng gói backend thành image chạy uvicorn. |

### 2.2 `app/`: mã nguồn chính

| Đọc | File | Thêm | Mục đích |
|---|---|---|---|
| 1 | `app/main.py` | C6 | **Điểm vào**: tạo FastAPI app, CORS, và gắn toàn bộ router dưới `/api` (dòng `app.include_router(...)` cuối file). Danh sách các nhóm API nằm ở `app/routers/__init__.py`. |
| 2 | `app/core/config.py` | C5 | Đọc biến môi trường thành object cấu hình. |
| 3 | `app/db/session.py` | C5 | `tx()`: mở kết nối, mỗi lần gọi là một transaction; lỗi ràng buộc từ DB được đổi thành HTTP 409. |
| 4 | `app/core/security.py` | C5 | Băm mật khẩu bằng bcrypt, tạo và đọc JWT, dependency `need(*roles)` để phân quyền theo vai trò. |
| 5 | `app/core/pagination.py` | C6 | Hàm phân trang dùng chung (`page`, `size`, `total`). |
| 6 | `app/schemas/common.py`, `filters.py` | C5 / C6 | Kiểu dữ liệu dùng chung và tham số lọc/sắp xếp danh sách. |
| 7 | `app/schemas/auth.py`, `admin.py` | C6 | Body đăng nhập, đăng ký, đổi mật khẩu và quản lý user. |
| 8 | `app/schemas/registration.py`, `violation.py`, `insurance.py` | C5 | Body cho ba nghiệp vụ: đăng ký/sang tên, vi phạm, bảo hiểm. |
| 9 | `app/services/common.py` | C5 | Hàm tiện ích SQL dùng chung (lấy một dòng, kiểm tra tồn tại…). |
| 10 | `app/services/registration.py` | C5 | **Nghiệp vụ 1**: nộp, duyệt và từ chối hồ sơ đăng ký mới/sang tên; cấp biển số; đổi chủ xe. |
| 11 | `app/services/violation.py` | C5 | **Nghiệp vụ 2**: ghi nhận, xác minh, ra thông báo phạt, hủy và nộp phạt (dùng `FOR UPDATE` chống nộp trùng). |
| 12 | `app/services/insurance.py` | C5 | **Nghiệp vụ 3**: mua hợp đồng, nộp, duyệt và chi trả bồi thường; bồi thường mất cắp sẽ đánh dấu xe bị mất. |
| 13 | `app/services/report.py` | C5 | Truy vấn thống kê cho trang báo cáo. |
| 14 | `app/services/audit.py` | C7 | Ghi `audit_log` mỗi khi cán bộ hoặc admin thao tác. |
| 15 | `app/routers/auth.py` | C6 | `/auth`: đăng nhập, đăng ký, thông tin tài khoản, đổi mật khẩu. |
| 16 | `app/routers/catalog.py` | C6 | Trả về danh mục cho dropdown (loại xe, loại vi phạm, hãng bảo hiểm…). |
| 17 | `app/routers/owner/*.py` (`me`, `vehicles`, `requests`, `violations`, `insurance`) | C5 / C6 | API cho **chủ xe**: xe của tôi, hồ sơ, vi phạm, hợp đồng và bồi thường. |
| 18 | `app/routers/officer/*.py` (`requests`, `vehicles`, `violations`, `claims`, `reports`) | C5 / C6 | API cho **cán bộ**: hàng chờ hồ sơ, tra cứu xe, xử lý vi phạm, xét bồi thường, báo cáo. |
| 19 | `app/routers/details.py` | C6 | Trang chi tiết dùng chung cho nhiều vai trò (hồ sơ, vi phạm, claim…), kiểm tra quyền xem. |
| 20 | `app/routers/attachments.py` | C7 | Tải lên, tải xuống và xóa file đính kèm. |
| 21 | `app/routers/admin.py` | C6 | Quản lý user, khóa/mở khóa, đặt lại mật khẩu, xem audit log. |
| 22 | `app/routers/__init__.py` và các `__init__.py` khác | C5 / C6 | Đánh dấu package Python, gom router con. |

### 2.3 Script và test

| Đọc | File | Thêm | Mục đích |
|---|---|---|---|
| 1 | `scripts/set_demo_passwords.py` | C6 | Đặt cùng một mật khẩu demo cho mọi user trong `seed.sql` để đăng nhập thử. |
| 2 | `pytest.ini`, `tests/conftest.py` | C6 | Cấu hình pytest và fixture (client, DB test, token theo vai trò). |
| 3 | `tests/unit/test_security.py`, `test_routes.py` | C6 | Test không cần DB: băm mật khẩu, JWT, danh sách route. |
| 4 | `tests/integration/test_auth_and_rbac.py`, `test_admin_users.py`, `test_officer_lists_and_details.py` | C6 | Đăng nhập, phân quyền, admin, danh sách và chi tiết của cán bộ. |
| 5 | `tests/integration/test_registration_transfer.py`, `test_insurance_claims.py`, `test_attachments.py`, `test_audit_and_reports.py` | C7 | Test từng nghiệp vụ từ đầu đến cuối với DB thật. |
| 6 | `tests/concurrency/test_pay_violation.py` (C6), `test_parallel_actions.py` (C7) | C6 / C7 | Test đồng thời: hai người cùng nộp phạt hoặc cùng duyệt thì chỉ một người thành công. |

---

## 3. Frontend (`frontend/`)

**Ý tưởng:** đọc **cấu hình build**, rồi **khung app** (main, routes, layout), tới tầng **dữ liệu** (`api` → `hooks`), **component** dùng chung, rồi **pages** theo vai trò.

Luồng dữ liệu: `pages/*` gọi `hooks/*` (React Query, cache) → `api/*` (axios qua `client.js`) → backend.

### 3.1 Cấu hình và chạy

| Đọc | File | Thêm | Mục đích |
|---|---|---|---|
| 1 | `README.md` | C4 | Cách cài và chạy frontend. |
| 2 | `package.json` | C4 | Thư viện (React 18, react-router 6, React Query 5, axios) và các lệnh `dev`/`build`. |
| 3 | `.env.example` | C4 | `VITE_API_URL` và `VITE_USE_MOCK` (bật dữ liệu giả, không cần backend). |
| 4 | `vite.config.js`, `index.html` | C4 | Cấu hình Vite (plugin React, cổng 5173) và file HTML gốc. |
| 5 | `Dockerfile`, `nginx.conf` | C4 | Build ra file tĩnh và phục vụ bằng nginx. Trình duyệt gọi thẳng backend theo `VITE_API_URL`, nginx không chuyển tiếp `/api`. |
| 6 | `.dockerignore` | C8 | Không đưa `node_modules`, `dist` và `.env` vào image. |

### 3.2 Khung ứng dụng

| Đọc | File | Thêm | Mục đích |
|---|---|---|---|
| 1 | `src/main.jsx` | C4 | Điểm vào: gắn React Query, Router, AuthProvider, Toast. |
| 2 | `src/App.jsx` | C4 | Component gốc, render bộ route. |
| 3 | `src/routes/index.jsx` | C4 | **Bản đồ trang**: route chủ xe và `STAFF_PORTALS` cho từng vai trò cán bộ. |
| 4 | `src/routes/ProtectedRoute.jsx` | C4 | Chặn trang khi chưa đăng nhập hoặc sai vai trò. |
| 5 | `src/auth/AuthContext.jsx` | C4 | Lưu token và user, cung cấp hàm login/logout. |
| 6 | `src/auth/validation.js` | C7 | Kiểm tra dữ liệu form đăng ký và đổi mật khẩu. |
| 7 | `src/constants/roles.js`, `status.js` | C4 | Tên vai trò, nhãn và màu trạng thái. |
| 8 | `src/constants/nav.js` | C7 | Menu bên trái theo từng vai trò. |
| 9 | `src/layouts/OwnerLayout.jsx` | C4 | Khung trang chủ xe. |
| 10 | `src/layouts/AppLayout.jsx` | C7 | Khung trang chung có sidebar (dùng cho cán bộ). |
| 11 | `src/styles/index.css` | C4 | Toàn bộ CSS tự viết, chia thành từng phần đánh số. |

### 3.3 Tầng dữ liệu

| Đọc | File | Thêm | Mục đích |
|---|---|---|---|
| 1 | `src/api/client.js` | C4 | Instance axios: gắn JWT, xử lý 401, chuyển sang mock khi `VITE_USE_MOCK`. |
| 2 | `src/api/mockData.js` | C4 | Dữ liệu giả cho chế độ mock. |
| 3 | `src/api/auth.js`, `vehicles.js`, `violations.js`, `payments.js` | C4 | Gọi API đăng nhập, xe, vi phạm và thanh toán của chủ xe. |
| 4 | `src/api/requests.js`, `policies.js`, `claims.js`, `attachments.js` | C7 | Gọi API hồ sơ, hợp đồng, bồi thường và đính kèm của chủ xe. |
| 5 | `src/api/staff.js` | C9 | Toàn bộ API của cán bộ và admin. |
| 6 | `src/hooks/usePagedQuery.js` | C7 | Hook chung cho danh sách có phân trang và bộ lọc. |
| 7 | `src/hooks/useVehicles.js`, `useViolations.js` | C4 | Hook React Query cho xe và vi phạm. |
| 8 | `src/hooks/useRequests.js`, `usePolicies.js`, `useClaims.js`, `useAttachments.js` | C7 | Hook cho hồ sơ, hợp đồng, bồi thường và đính kèm. |
| 9 | `src/hooks/useStaff.js` | C9 | Hook cho mọi trang cán bộ; mutation xong sẽ làm mới cache `["staff"]`. |
| 10 | `src/utils/format.js`, `errors.js` | C4 | Định dạng tiền, ngày, biển số; lấy thông báo lỗi từ response. |
| 11 | `src/utils/params.js`, `files.js`, `requests.js`, `violations.js`, `policies.js`, `claims.js` | C7 | Dựng query string, kiểm tra file, và logic hiển thị riêng của từng nghiệp vụ. |

### 3.4 Component dùng chung

| Đọc | File | Thêm | Mục đích |
|---|---|---|---|
| 1 | `src/components/feedback/State.jsx` | C4 | Trạng thái đang tải, lỗi, rỗng. |
| 2 | `src/components/ui/*` (`DataTable`, `Pagination`, `Filters`, `Field`, `Modal`, `ConfirmDialog`, `Toast`) | C7 | Bộ UI cơ bản: bảng, phân trang, bộ lọc, ô nhập, hộp thoại, thông báo. |
| 3 | `src/components/domain/StatusBadge.jsx`, `VehicleCard.jsx`, `OwnershipTimeline.jsx` | C4 | Huy hiệu trạng thái, thẻ xe, lịch sử chủ sở hữu. |
| 4 | `src/components/domain/` (`TransferSteps`, `ClaimSteps`, `EventTimeline`, `PolicyBadge`, `PolicyLine`, `PayViolationDialog`, `PayPolicyDialog`, `AttachmentPanel`) | C7 | Component riêng cho nghiệp vụ: các bước sang tên/bồi thường, dòng thời gian, thanh toán, đính kèm. |
| 5 | `src/components/staff/PagedTable.jsx`, `FormDialog.jsx`, `ReportTable.jsx` | C9 | Bảng có phân trang và tab trạng thái, hộp thoại form, bảng báo cáo có thanh tỉ lệ. |

### 3.5 Pages, theo vai trò

| Đọc | Thư mục / file | Thêm | Mục đích |
|---|---|---|---|
| 1 | `pages/auth/LoginPage.jsx` | C4 | Đăng nhập. |
| 2 | `pages/auth/RegisterPage.jsx`, `pages/account/ChangePasswordPage.jsx` | C7 | Đăng ký tài khoản chủ xe, đổi mật khẩu. |
| 3 | `pages/owner/HomePage.jsx`, `VehicleDetailPage.jsx`, `MyViolationsPage.jsx` | C4 | Chủ xe: trang chủ, chi tiết xe, danh sách vi phạm. |
| 4 | `pages/owner/` (11 trang còn lại: `RegisterVehicle`, `Transfer`, `MyRequests`, `RequestDetail`, `ViolationDetail`, `BuyPolicy`, `MyPolicies`, `PolicyDetail`, `NewClaim`, `MyClaims`, `ClaimDetail`) | C7 | Chủ xe: nộp hồ sơ, sang tên, nộp phạt, mua bảo hiểm, yêu cầu bồi thường. |
| 5 | `pages/registrar/*` (`RequestQueue`, `RequestReview`, `VehicleSearch`, `VehicleRecord`) | C9 | Cán bộ đăng ký xe: duyệt hồ sơ, cấp biển, tra cứu xe, xử lý xe mất cắp. |
| 6 | `pages/enforcement/*` (`ViolationQueue`, `ViolationReview`) | C9 | Cán bộ CSGT: ghi nhận, xác minh, ra thông báo phạt, hủy vi phạm. |
| 7 | `pages/insurer/*` (`ClaimQueue`, `ClaimReview`) | C9 | Nhân viên bảo hiểm: xét duyệt và chi trả bồi thường. |
| 8 | `pages/reports/*` (`ViolationReport`, `InsuranceReport`) | C9 | Báo cáo thống kê; trang admin cũng nhúng lại hai trang này. |
| 9 | `pages/admin/*` (`Users`, `UserDetail`, `AuditLog`, `AdminReports`) | C9 | Admin: quản lý tài khoản, nhật ký thao tác, báo cáo tổng. |
| 10 | `pages/dev/UiKitPage.jsx` | C7 | Trang xem thử bộ component UI, chỉ dùng khi phát triển. |
