# Phạm vi sử dụng AI

Ghi ngắn gọn, trung thực. Mỗi thành viên tự hiểu và kiểm chứng phần mã mình nộp.

| Thành viên     | Công cụ AI         | Dùng cho việc                                                                                                                               | Cách kiểm chứng                                                                                                                         |
| -------------- | ------------------ | ------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| Phạm Xuân Khoa | Claude (Anthropic) | Đọc và giải thích cấu trúc frontend cổng cán bộ trong nhánh nqk-branch; hướng dẫn thao tác Git để gộp nhánh; hướng dẫn viết README frontend | Tự chạy `npm run dev` kiểm tra giao diện; đối chiếu nội dung README với file `.env.example`, `seed.sql`; nhóm trưởng duyệt Pull Request |
| Phạm Xuân Khoa | Claude (Anthropic) | Issue #27: hướng dẫn chạy dữ liệu, soạn script tạo file minh chứng và nội dung README                                                       | Tự chạy trên PostgreSQL 16 bằng Docker, kiểm tra số dòng và Q01–Q11 đều chạy thành công                                                 |
