# Minh chứng triển khai 3 VM (Issue #19)

- reboot lại VM1
  CONTAINER ID IMAGE COMMAND CREATED STATUS PORTS NAMES
  65564a7df60b vm1-frontend-frontend "/docker-entrypoint.…" 30 minutes ago Up About a minute 0.0.0.0:80->80/tcp, [::]:80->80/tcp vm1-frontend-frontend-1

- reboot lại VM2
  CONTAINER ID IMAGE COMMAND CREATED STATUS PORTS NAMES
  9db2022b4600 vm2-backend-backend "uvicorn app.main:ap…" 28 minutes ago Up 43 seconds (healthy) 0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp vm2-backend-backend-1 - các luật:
  - các luật:
    -N DOCKER-USER
    -A DOCKER-USER -s 192.168.64.130/32 -i ens33 -p tcp -m tcp --dport 8000 -j ACCEPT
    -A DOCKER-USER -i ens33 -p tcp -m tcp --dport 8000 -j DROP

- reboot lại VM3
  CONTAINER ID IMAGE COMMAND CREATED STATUS PORTS NAMES
  b659ea449d30 postgres:16 "docker-entrypoint.s…" 42 minutes ago Up 52 seconds (healthy) 0.0.0.0:5432->5432/tcp, [::]:5432->5432/tcp vm3-db-storage-db-1
  khoa@vm3-database:~$ sudo iptables -S DOCKER-USER
  - các luật:
    -N DOCKER-USER
    -A DOCKER-USER -s 192.168.64.132/32 -i ens33 -p tcp -m tcp --dport 5432 -j ACCEPT
    -A DOCKER-USER -i ens33 -p tcp -m tcp --dport 5432 -j DROP

- Test từ máy ngoài "Test-Connecttion" cổng 8000
  WARNING: TCP connect to (192.168.64.132 : 8000) failed

  ComputerName : 192.168.64.132
  RemoteAddress : 192.168.64.132
  RemotePort : 8000
  InterfaceAlias : VMware Network Adapter VMnet8
  SourceAddress : 192.168.64.1
  PingSucceeded : True
  PingReplyDetails (RTT) : 4 ms
  TcpTestSucceeded : False
  -> Sau khi test, mở lại trình duyệt vẫn đăng nhập hai tài khoản "bao.truong" và "canbo_dk01" vẫn bình thường

- Test từ máy ngoài "Test-NetConnection" tới VM3 cổng 5432 (đo lại ngày 25/12/2026; lần đo trước nhắm nhầm vào VM2)

![Máy ngoài bị chặn ở VM3:5432](issue-19/11-port-5432-external-blocked.png)

![Chủ xe đăng nhập được ở http://192.168.64.130](img/15-owner-vm1-port80.png)
![Cán bộ đăng nhập được ở http://192.168.64.130:3001](img/15-staff-vm1-port3001.png)

![kết quả df -h | grep vm3-uploads trên VM2 sau khi reboot](issue-19/01-nfs-mount-after-reboot.png)
![kết quả docker compose ps trên VM2 cho thấy container backend ở trạng thái Up ... (healthy)](issue-19/03-backend-healthy.png)
![kết quả lệnh đo cổng 5432 từ VM1 trả về BLOCKED](issue-19/05-port-5432-vm1-blocked.png)
![kết quả lệnh đo cổng 5432 từ VM2 trả về OPEN](issue-19/06-port-5432-vm2-open.png)

## Kiểm tra bổ sung (25/12/2026)

### Cơ sở dữ liệu ở bản 0005, không còn cột emission_standard

![Alembic 0005](issue-19/07-alembic-0005.png)

### Upload file thật qua web, lưu trên VM3

![ls -la /srv/uploads trên VM3](issue-19/08-upload-vm3.png)

### Sau khi khởi động lại 3 VM

![VM2: backend healthy, thư mục uploads là NFS](issue-19/09-vm2-after-reboot.png)
![Tải lại file đính kèm sau reboot](issue-19/10-download-after-reboot.png)

### Luật DOCKER-USER trên VM3 còn sau khi reboot

![iptables -S DOCKER-USER trên VM3](issue-19/12-vm3-docker-user-after-reboot.png)
