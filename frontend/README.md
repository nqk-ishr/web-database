# Frontend – Hệ thống quản lý phương tiện giao thông

React 18 + Vite, React Router, React Query, Axios. Có hai cổng:

- Cổng chủ xe: xe của tôi, đăng ký mới, sang tên, bảo hiểm, bồi thường, vi phạm.
- Cổng quản lý: cán bộ đăng ký, cán bộ xử lý vi phạm, nhân viên bảo hiểm, quản trị (kèm báo cáo).

## Chạy trên máy

```bash
cd frontend
cp .env.example .env.local     # rồi sửa các biến bên dưới
npm install
npm run dev:owner              # web chủ xe: http://localhost:3000
npm run dev:staff              # web quản lý: http://localhost:3001
```

`npm run dev` tương đương `dev:owner`. Chạy hai web cùng lúc thì mở hai terminal. Đổi biến môi trường xong phải dừng và chạy lại.

| Lệnh                  | Tác dụng                           |
| --------------------- | ---------------------------------- |
| `npm run dev:owner`   | Chạy web chủ xe (cổng 3000)        |
| `npm run dev:staff`   | Chạy web quản lý (cổng 3001)       |
| `npm run build:owner` | Build web chủ xe vào `dist/owner`  |
| `npm run build:staff` | Build web quản lý vào `dist/staff` |

| Biến             | Ý nghĩa                                                                                     |
| ---------------- | ------------------------------------------------------------------------------------------- |
| `VITE_API_URL`   | Địa chỉ backend, ví dụ `http://localhost:8000/api`                                          |
| `VITE_USE_MOCK`  | `true`: dùng dữ liệu giả, chỉ cho cổng chủ xe, không cần backend. `false`: gọi backend thật |
| `VITE_OWNER_URL` | Địa chỉ web chủ xe, dùng cho liên kết ở trang đăng nhập của web quản lý                     |
| `VITE_STAFF_URL` | Địa chỉ web quản lý khi triển khai; không hiển thị liên kết từ cổng chủ xe để tránh công khai cổng quản lý |

Cổng quản lý luôn gọi backend thật, không có dữ liệu giả.

## Tài khoản demo (backend thật)

Mật khẩu chung `Demo@123` sau khi chạy `backend/scripts/set_demo_passwords.py`.

| Vai trò              | Tên đăng nhập |
| -------------------- | ------------- |
| Chủ xe               | `bao.truong`  |
| Cán bộ đăng ký       | `canbo_dk01`  |
| Cán bộ xử lý vi phạm | `canbo_vp01`  |
| Nhân viên bảo hiểm   | `bh_demoa01`  |
| Quản trị             | `admin01`     |

## Cấu trúc `src/`

- `api/`: hàm gọi backend (`staff.js` cho cổng quản lý)
- `hooks/`: React Query bọc các hàm API
- `pages/`: owner, registrar, enforcement, insurer, admin, reports
- `components/`: ui (dùng chung), domain, staff
- `constants/nav.js`: menu theo vai trò; `routes/index.jsx`: route và chặn quyền theo vai trò

## Build và triển khai

`npm run build` build cả hai web vào `dist/owner` và `dist/staff` (hoặc từng web: `build:owner`, `build:staff`). Dockerfile chọn web cần build bằng build arg `APP=owner|staff` rồi phục vụ bằng nginx; `VITE_API_URL`, `VITE_OWNER_URL`, `VITE_STAFF_URL` cũng truyền qua build arg.
Lỗi nghiệp vụ backend trả dạng `{ "detail": "<tiếng Việt>" }`.
