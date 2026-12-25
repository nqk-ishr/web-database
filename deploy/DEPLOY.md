# Triển khai 03 VM

Ba máy ảo VMware (Ubuntu Server 26.04), cùng mạng NAT VMnet8, IP tĩnh. Mỗi VM chạy một dịch vụ bằng Docker Compose.

| VM   | Địa chỉ        | Dịch vụ                                              | Cổng                        | Ai được truy cập |
| ---- | -------------- | ---------------------------------------------------- | --------------------------- | ---------------- |
| VM 1 | 192.168.64.130 | 2 web (React) + nginx reverse proxy: chủ xe, quản lý | 80 (chủ xe), 3001 (quản lý) | Mọi người dùng   |
| VM 2 | 192.168.64.132 | Backend (FastAPI)                                    | 8000                        | Chỉ VM 1         |
| VM 3 | 192.168.64.134 | PostgreSQL 16, NFS server (tệp tải lên)              | 5432, 2049                  | Chỉ VM 2         |

Luồng: trình duyệt → VM1 (`/` là giao diện, `/api/` được nginx chuyển sang VM2) → VM2 → VM3. Frontend không kết nối trực tiếp PostgreSQL.

## Chuẩn bị chung cho cả 3 VM

1. Cài Docker và Docker Compose, thêm người dùng vào nhóm docker: `sudo usermod -aG docker $USER`, đăng nhập lại.
2. Đặt IP tĩnh bằng netplan (bảng trên); kiểm tra 3 VM ping được nhau.
3. Lấy mã nguồn: `git clone -b main https://github.com/nqk-ishr/web-database.git`

Mỗi VM có một thư mục cấu hình riêng trong `deploy/`, kèm file mẫu `.env.example`. File `.env` chỉ tạo trên VM, không commit.

Thứ tự triển khai và bật máy: VM 3 → VM 2 → VM 1.

## VM 3: cơ sở dữ liệu (`deploy/vm3-db-storage`)

1. `cp .env.example .env`, điền `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` (`vehicle_db`).
2. `docker compose up -d --build`. Lần đầu volume trống nên PostgreSQL tự nạp `schema.sql` và `seed.sql`; dịch vụ `migrate` chạy Alembic (audit_log, attachments, view `v_vehicle_overview`, 2 chỉ mục) rồi thoát.
3. Kiểm tra: `docker compose ps -a` (`db` healthy, `migrate` Exited 0), `SELECT count(*) FROM users;` trả 17.
4. Chặn truy cập, chỉ cho VM 2 vào cổng 5432. Luật `ufw` không chặn được cổng container Docker, nên đặt vào chuỗi `DOCKER-USER`. Dùng một service systemd để nạp lại luật mỗi khi Docker khởi động (`ufw` và gói `iptables-persistent` xung đột nhau, cài cái này sẽ gỡ cái kia):

```bash
sudo tee /etc/systemd/system/docker-user-5432.service > /dev/null <<'EOT'
[Unit]
Description=Chi cho VM2 truy cap cong 5432
After=docker.service
Requires=docker.service
PartOf=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/usr/sbin/iptables -F DOCKER-USER
ExecStart=/usr/sbin/iptables -A DOCKER-USER -i ens33 -s 192.168.64.132 -p tcp --dport 5432 -j ACCEPT
ExecStart=/usr/sbin/iptables -A DOCKER-USER -i ens33 -p tcp --dport 5432 -j DROP

[Install]
WantedBy=multi-user.target docker.service
EOT
sudo systemctl daemon-reload
sudo systemctl enable --now docker-user-5432.service
sudo iptables -S DOCKER-USER
```

Kiểm tra từ máy ngoài (PowerShell): `Test-NetConnection 192.168.64.134 -Port 5432` phải trả `TcpTestSucceeded : False`.

Lưu ý: mật khẩu PostgreSQL chỉ được đặt lúc tạo volume lần đầu. Đổi `.env` sau đó không đổi mật khẩu trong CSDL; dùng `ALTER USER` hoặc `docker compose down -v` để tạo lại.

### NFS server cho tệp tải lên

Backend trong container chạy bằng `appuser` (UID 1000), nên thư mục chia sẻ phải thuộc UID 1000.

```bash
sudo apt update && sudo apt install -y nfs-kernel-server
sudo mkdir -p /srv/uploads
sudo chown 1000:1000 /srv/uploads
sudo chmod 775 /srv/uploads
echo '/srv/uploads 192.168.64.132(rw,sync,no_subtree_check,no_root_squash)' | sudo tee -a /etc/exports
sudo exportfs -ra
sudo systemctl enable --now nfs-kernel-server
```

Kiểm tra: `sudo exportfs -v` thấy `/srv/uploads` chỉ cấp cho `192.168.64.132`. Nếu VM 3 đang bật `ufw`, cho phép VM 2 vào NFS: `sudo ufw allow from 192.168.64.132 to any port 2049 proto tcp`.

## VM 2: backend (`deploy/vm2-backend`)

### Mount NFS (làm trước khi chạy container)

```bash
sudo apt update && sudo apt install -y nfs-common
sudo mkdir -p /mnt/vm3-uploads
echo '192.168.64.134:/srv/uploads /mnt/vm3-uploads nfs defaults,_netdev 0 0' | sudo tee -a /etc/fstab
sudo mount -a
df -h /mnt/vm3-uploads
```

Bắt Docker chờ NFS mount xong. Nếu thiếu bước này, sau khi khởi động lại container có thể dùng thư mục cục bộ và upload bị `Permission denied`.

```bash
sudo mkdir -p /etc/systemd/system/docker.service.d
printf '[Unit]\nRequiresMountsFor=/mnt/vm3-uploads\n' | sudo tee /etc/systemd/system/docker.service.d/nfs.conf
sudo systemctl daemon-reload
```

Nếu VM 2 bật trước VM 3 và Docker không chạy: bật VM 3, rồi `sudo systemctl start docker`.

### Chạy backend

1. `cp .env.example .env`, thay các placeholder (`<POSTGRES_USER>`, `<POSTGRES_PASSWORD>`, `<POSTGRES_DB>` khớp với VM 3; `<CHANGE_ME_STRONG_SECRET>` sinh bằng `openssl rand -hex 32`; `<VM1_IP>`).
2. `docker compose up -d --build`
3. Đặt mật khẩu cho tài khoản demo: `docker compose exec backend python scripts/set_demo_passwords.py` (mật khẩu chung `Demo@123`, chỉ dùng cho demo).
4. Kiểm tra: `curl http://localhost:8000/api/health` trả `{"status":"ok"}`; `docker compose exec backend df -h /var/app/uploads` hiện `192.168.64.134:/srv/uploads`.
5. Chặn truy cập, chỉ cho VM 1 vào cổng 8000: hai luật `DOCKER-USER` như VM 3 nhưng cổng 8000 và nguồn 192.168.64.130 (lưu luật bằng service tương tự, đặt tên `docker-user-8000.service`, hoặc `iptables-persistent` nếu máy không dùng `ufw`). Sau khi khởi động lại, kiểm tra bằng `sudo iptables -S DOCKER-USER`.

Tệp đính kèm được lưu trên VM 3 qua NFS; `docker-compose.yml` bind mount `/mnt/vm3-uploads` vào `/var/app/uploads`.

**Tệp trong volume cũ:** bản trước lưu tệp ở volume `vm2-backend_uploads` trên VM 2. Khi chuyển sang NFS (25/12/2026) đã kiểm tra volume này trống, nên không cần copy. Nếu triển khai ở máy mà volume còn tệp, copy sang NFS trước khi chạy:

```bash
sudo cp -a /var/lib/docker/volumes/vm2-backend_uploads/_data/. /mnt/vm3-uploads/
sudo chown -R 1000:1000 /mnt/vm3-uploads
```

## VM 1: frontend (`deploy/vm1-frontend`)

VM 1 chạy hai web từ cùng một mã nguồn: web chủ xe tại `http://192.168.64.130` (cổng 80) và web quản lý tại `http://192.168.64.130:3001`.

1. `cp .env.example .env` (đặt `VM1_IP`), rồi `docker compose up -d --build --remove-orphans`. Build React với `VITE_API_URL=/api`; `nginx.conf` trong thư mục này chuyển `/api/` sang `http://192.168.64.132:8000`. Cờ `--remove-orphans` xóa container `frontend` của bản cũ (service này đã đổi tên thành `frontend-owner`); nếu không, container cũ vẫn giữ cổng 80 và Docker báo "port is already allocated".
2. Nếu VM 1 bật tường lửa, mở cổng 3001: `sudo ufw allow 3001/tcp` (luật `ufw` không chặn được cổng container Docker, nên thường không cần; chỉ cần khi `ufw` đang bật và có chặn).
3. Kiểm tra cả hai web:
   - `docker compose ps`: `frontend-owner` và `frontend-staff` đều `Up`.
   - `curl -I http://localhost` và `curl -I http://localhost:3001` đều trả `200`.
   - Mở `http://192.168.64.130`, đăng nhập `bao.truong`. Mở `http://192.168.64.130:3001`, đăng nhập `canbo_dk01`.

## Kiểm tra sau khi khởi động lại

Các container đặt `restart: unless-stopped` nên tự chạy lại. Tắt cả 3 VM, bật lại theo thứ tự VM 3 → VM 2 → VM 1 và kiểm tra:

- `docker ps` trên từng VM thấy container `Up`; luật `DOCKER-USER` còn nguyên.
- Trên VM 2: `docker compose exec backend df -h /var/app/uploads` hiện `192.168.64.134:/srv/uploads`.
- Đăng nhập lại thành công, dữ liệu vẫn còn, tệp đính kèm đã upload vẫn tải về được.
- Trên VM 3: `SELECT version_num FROM alembic_version;` trả `0005`.
- Từ máy ngoài, `Test-NetConnection` tới `192.168.64.134:5432` và `192.168.64.132:8000` đều bị chặn.

Minh chứng: `docs/evidence/08-three-vm.md`.

## Tài khoản demo

Mật khẩu chung `Demo@123`: chủ xe `bao.truong`, cán bộ đăng ký `canbo_dk01`, cán bộ xử lý vi phạm `canbo_vp01`, nhân viên bảo hiểm `bh_demoa01`, quản trị `admin01`.

```

```
