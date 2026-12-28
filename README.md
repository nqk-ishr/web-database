# Hệ thống web quản lý phương tiện giao thông

Quản lý đăng ký, sang tên, xử lý vi phạm phạt nguội và bảo hiểm trách nhiệm dân sự bắt buộc của phương tiện.
Project cuối kỳ, học phần *Cơ sở dữ liệu Web và Hệ thống thông tin*.

Hệ thống có hai web dùng chung một API:

- **Web chủ xe:** xem xe của mình, gửi hồ sơ đăng ký và sang tên, nộp phạt, mua bảo hiểm, yêu cầu bồi thường.
- **Web quản lý:** cán bộ đăng ký, cán bộ xử lý vi phạm, nhân viên bảo hiểm và quản trị.

Ba nghiệp vụ chính:

1. Đăng ký xe và sang tên: chủ xe gửi hồ sơ, bên mua xác nhận, cán bộ duyệt.
2. Vi phạm và nộp phạt: cán bộ ghi nhận, xác minh, ra quyết định; chủ xe nộp phạt.
3. Bảo hiểm và bồi thường: chủ xe mua gói, gửi yêu cầu; nhân viên bảo hiểm thẩm định và chi trả.

Dữ liệu là giả lập, thanh toán dùng cổng mô phỏng.

## Công nghệ

PostgreSQL 16, Python 3.12/FastAPI, React 18/Vite, Alembic, Docker Compose, GitHub Actions.

## Kiến trúc triển khai (03 VM)

| VM | Thành phần |
|---|---|
| VM 1 | Hai web React và nginx reverse proxy |
| VM 2 | Backend FastAPI |
| VM 3 | PostgreSQL 16, lưu trữ tệp tải lên (NFS) |

Trình duyệt chỉ gọi VM 1, VM 1 chuyển `/api/` sang VM 2, VM 2 kết nối VM 3. Cách dựng: [deploy/DEPLOY.md](deploy/DEPLOY.md).

## Chạy cục bộ

Cần Git và Docker (Docker Desktop trên Windows). Các lệnh chạy bằng PowerShell, tại thư mục gốc của repo.

**1. Lấy mã nguồn và tạo file cấu hình**

```powershell
git clone https://github.com/nqk-ishr/web-database.git
cd web-database
cp .env.example .env
```

**2. Sửa `.env`**

- `POSTGRES_PASSWORD`: mật khẩu tự đặt, chỉ dùng chữ và số.
- `JWT_SECRET`: chuỗi ngẫu nhiên từ 32 ký tự trở lên.

Các biến còn lại giữ nguyên. Không commit file `.env`.

**3. Dựng và chạy**

```powershell
docker compose up -d --build
```

Lần đầu, PostgreSQL tự nạp `schema.sql` và `seed.sql`, sau đó dịch vụ `migrate` chạy Alembic rồi thoát.

**4. Đặt mật khẩu cho tài khoản demo**

```powershell
docker compose exec backend python scripts/set_demo_passwords.py
```

**5. Mở hệ thống**

| Địa chỉ | Nội dung |
|---|---|
| http://localhost:3000 | Web chủ xe |
| http://localhost:3001 | Web quản lý |
| http://localhost:8000/api/docs | Tài liệu API (Swagger) |

**Lệnh hay dùng**

| Lệnh | Tác dụng |
|---|---|
| `docker compose ps -a` | Xem trạng thái; `migrate` ở trạng thái `Exited (0)` là đúng |
| `docker compose logs backend` | Xem log backend |
| `docker compose down` | Dừng, giữ dữ liệu |
| `docker compose down -v` | Dừng và **xóa toàn bộ dữ liệu**; lần chạy sau nạp lại từ đầu |

**Lỗi thường gặp**

- Cổng 5432 đã bị chiếm (máy có sẵn PostgreSQL): trong `docker-compose.yml`, sửa `"5432:5432"` của dịch vụ `db` thành `"5433:5432"` rồi chạy lại.
- Đổi `POSTGRES_PASSWORD` sau lần chạy đầu thì backend không kết nối được, vì mật khẩu chỉ được đặt khi tạo volume. Dùng lại mật khẩu cũ, hoặc chạy `docker compose down -v`.
- Đăng nhập báo sai mật khẩu: chưa chạy bước 4.

## Tài khoản demo

Mật khẩu chung sau bước 4: `Demo@123`. Đây là dữ liệu giả lập, không dùng cho môi trường thật.

| Web | Vai trò | Tên đăng nhập |
|---|---|---|
| Chủ xe (3000) | Chủ xe | `bao.truong` |
| Chủ xe (3000) | Chủ xe, dùng làm bên mua khi thử sang tên | `diep.lam` |
| Quản lý (3001) | Cán bộ đăng ký | `canbo_dk01` |
| Quản lý (3001) | Cán bộ xử lý vi phạm | `canbo_vp01` |
| Quản lý (3001) | Nhân viên bảo hiểm (công ty A) | `bh_demoa01` |
| Quản lý (3001) | Nhân viên bảo hiểm (công ty B) | `bh_demob01` |
| Quản lý (3001) | Quản trị | `admin01` |

Mỗi web chỉ nhận vai trò của nó: tài khoản chủ xe không đăng nhập được vào web quản lý và ngược lại.

## Nạp dữ liệu

| Bộ dữ liệu | File | Quy mô |
|---|---|---|
| Demo | `database/seed.sql` | 152 dòng, tự nạp khi chạy lần đầu |
| Lớn | `database/generator/generate_large.sql` | 980.222 dòng, có 300.000 vi phạm |

`generate_large.sql` **xóa dữ liệu của các bảng** trước khi sinh, nên nạp vào một database riêng:

```powershell
docker compose cp database/. db:/tmp/database
docker compose exec db createdb -U vehicle_app vehicle_large
docker compose exec -w /tmp/database db psql -U vehicle_app -d vehicle_large -q -v ON_ERROR_STOP=1 -f schema.sql -f generator/generate_large.sql -f views/v_vehicle_overview.sql -f indexes/perf_indexes.sql
```

Số dòng từng bảng: [docs/evidence/01-row-counts.md](docs/evidence/01-row-counts.md).

## Kiểm thử

Kiểm thử ghi dữ liệu, nên chạy trên database riêng. Cần Python 3.12 trở lên và hệ thống đang chạy theo mục trên.

```powershell
docker compose cp database/. db:/tmp/database
docker compose exec db createdb -U vehicle_app vehicle_test
docker compose exec -w /tmp/database db psql -U vehicle_app -d vehicle_test -q -v ON_ERROR_STOP=1 -f schema.sql -f seed.sql

python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r backend/requirements-dev.txt -r database/requirements-migrations.txt

# Thay <mật khẩu> bằng POSTGRES_PASSWORD; thay 5432 nếu đã đổi cổng
$env:DATABASE_URL = "postgresql://vehicle_app:<mật khẩu>@localhost:5432/vehicle_test"
python backend/scripts/set_demo_passwords.py
cd database; alembic upgrade head
cd ../backend; pytest
```

CI trên GitHub Actions chạy cùng bộ kiểm thử này và build hai web ở mỗi lần push và Pull Request.
Chạy riêng frontend khi phát triển: [frontend/README.md](frontend/README.md).

## Phân công

| Họ tên | MSV | GitHub | Vai trò |
|---|---|---|---|
| Nguyễn Quang Khánh | 24001675 | [nqk-ishr](https://github.com/nqk-ishr) | Trưởng nhóm; backend; tích hợp và phát hành |
| Phạm Thị Thu Huế | 24001672 | [newfolderz](https://github.com/newfolderz) | CSDL; backend; nghiệp vụ dữ liệu |
| Trịnh Quang Hải | 24001666 | [24001666-debug](https://github.com/24001666-debug) | Frontend người dùng; thiết kế giao diện |
| Phạm Xuân Khoa | 24001676 | [24001676-bit](https://github.com/24001676-bit) | Frontend quản trị, thống kê; kiểm thử; hạ tầng |

| Người làm | Hạng mục | Người kiểm tra | Sản phẩm bàn giao | Minh chứng |
|---|---|---|---|---|
| Khánh | API báo cáo tình trạng xe | Huế | API, kiểm thử | [#11](https://github.com/nqk-ishr/web-database/issues/11), [PR #18](https://github.com/nqk-ishr/web-database/pull/18) |
| Khánh | Transaction, rollback, đồng thời | Huế | `docs/evidence/04` | [#22](https://github.com/nqk-ishr/web-database/issues/22), [PR #26](https://github.com/nqk-ishr/web-database/pull/26) |
| Khánh | README và mô tả API | Hải | `README.md`, `docs/api` | [#30](https://github.com/nqk-ishr/web-database/issues/30) |
| Huế | Gộp migration về Alembic | Khánh | `database/migrations`, `docs/evidence/06` | [#10](https://github.com/nqk-ishr/web-database/issues/10), [PR #17](https://github.com/nqk-ishr/web-database/pull/17) |
| Huế | ERD, từ điển dữ liệu, ràng buộc | Khánh | `docs/erd`, `docs/evidence/03` | [#21](https://github.com/nqk-ishr/web-database/issues/21), [PR #25](https://github.com/nqk-ishr/web-database/pull/25) |
| Huế | API quản lý danh mục, phân trang nợ phạt | Khánh | API, kiểm thử | [#29](https://github.com/nqk-ishr/web-database/issues/29) (đang làm) |
| Hải | Tách web chủ xe và web quản lý | Khoa | `frontend/` | [#12](https://github.com/nqk-ishr/web-database/issues/12), [PR #14](https://github.com/nqk-ishr/web-database/pull/14) |
| Hải | Danh sách hợp đồng cho nhân viên bảo hiểm | Huế | API, trang web, kiểm thử | [#20](https://github.com/nqk-ishr/web-database/issues/20), [PR #23](https://github.com/nqk-ishr/web-database/pull/23) |
| Hải | Chạy 3 luồng web chủ xe với CSDL thật | Khoa | Sửa lỗi, minh chứng | [#28](https://github.com/nqk-ishr/web-database/issues/28) (đang làm) |
| Khoa | View tình trạng xe, đo hiệu năng | Khánh | `database/views`, `docs/evidence/05` | [#9](https://github.com/nqk-ishr/web-database/issues/9), [PR #13](https://github.com/nqk-ishr/web-database/pull/13) |
| Khoa | Triển khai 2 web trên VM 1 | Hải | `deploy/vm1-frontend` | [#15](https://github.com/nqk-ishr/web-database/issues/15), [PR #16](https://github.com/nqk-ishr/web-database/pull/16) |
| Khoa | Lưu tệp trên VM 3, hoàn thiện 3 VM | Hải | `deploy/`, `docs/evidence/08` | [#19](https://github.com/nqk-ishr/web-database/issues/19), [PR #24](https://github.com/nqk-ishr/web-database/pull/24) |
| Khoa | Số dòng và kết quả 11 truy vấn | Huế | `docs/evidence/01`, `02` | [#27](https://github.com/nqk-ishr/web-database/issues/27), [PR #31](https://github.com/nqk-ishr/web-database/pull/31) |

Các phần làm trước khi nhóm dùng Issue (schema, dữ liệu mẫu, khung backend và frontend) xem trong [lịch sử commit](https://github.com/nqk-ishr/web-database/commits/main).

## Cấu trúc thư mục

```text
web-database/
├── docker-compose.yml       # chạy cả hệ thống trên một máy
├── .env.example             # mẫu cấu hình, không chứa bí mật
├── .github/workflows/ci.yml # kiểm thử backend, build hai web
├── backend/                 # FastAPI (VM 2)
│   ├── app/
│   │   ├── core/            # cấu hình, xác thực, phân quyền, phân trang
│   │   ├── db/              # kết nối, transaction, dịch lỗi ràng buộc
│   │   ├── routers/         # đường dẫn API: owner/, officer/ và phần dùng chung
│   │   ├── schemas/         # kiểm tra dữ liệu vào (Pydantic)
│   │   └── services/        # nghiệp vụ và transaction
│   ├── scripts/             # đặt mật khẩu demo
│   └── tests/               # unit, integration, concurrency
├── frontend/                # React (VM 1), build thành hai web
│   ├── owner/, staff/       # trang HTML của từng web
│   └── src/                 # api, hooks, pages, components, routes
├── database/                # PostgreSQL (VM 3)
│   ├── schema.sql, seed.sql # cấu trúc gốc và dữ liệu demo
│   ├── migrations/          # Alembic 0001 đến 0005
│   ├── views/, indexes/     # view v_vehicle_overview, 2 chỉ mục
│   ├── queries/             # 11 truy vấn nghiệp vụ
│   ├── generator/           # sinh bộ dữ liệu lớn
│   ├── report/              # kết quả EXPLAIN trước và sau tối ưu
│   └── scripts/             # sao lưu, phục hồi, đo EXPLAIN
├── deploy/                  # cấu hình từng VM và DEPLOY.md
└── docs/                    # ERD, mô tả API, minh chứng
```

## Tài liệu

- ERD: [docs/erd/erd.png](docs/erd/erd.png); mô tả trường: [docs/erd/data-dictionary.md](docs/erd/data-dictionary.md)
- Mô tả API: [docs/api/README.md](docs/api/README.md)
- Truy vấn nghiệp vụ: [database/queries/README.md](database/queries/README.md)
- Migration: [database/migrations/README.md](database/migrations/README.md)
- Triển khai 3 VM: [deploy/DEPLOY.md](deploy/DEPLOY.md)
- Hướng dẫn đọc code: [HUONG_DAN_DOC_CODE.md](HUONG_DAN_DOC_CODE.md)
- Phạm vi AI hỗ trợ: [AI_USAGE.md](AI_USAGE.md)

| Minh chứng | File |
|---|---|
| Số dòng từng bảng | [01-row-counts.md](docs/evidence/01-row-counts.md) |
| Truy vấn và kết quả | [02-queries-results.md](docs/evidence/02-queries-results.md) |
| Ràng buộc dữ liệu | [03-constraints-tests.md](docs/evidence/03-constraints-tests.md) |
| Transaction và đồng thời | [04-transaction-concurrency.md](docs/evidence/04-transaction-concurrency.md) |
| Hiệu năng, EXPLAIN | [05-performance-explain.md](docs/evidence/05-performance-explain.md) |
| Migration, sao lưu, phục hồi | [06-migration-backup-restore.md](docs/evidence/06-migration-backup-restore.md) |
| Triển khai 3 VM | [08-three-vm.md](docs/evidence/08-three-vm.md) |
