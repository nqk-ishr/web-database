# Báo cáo Project cuối kỳ

Báo cáo viết bằng LaTeX. File chính là `main.tex`, mỗi chương một file để cả nhóm viết cùng lúc mà không sửa trùng.

## Ai viết phần nào

| File | Nội dung | Người viết | Người kiểm tra |
|---|---|---|---|
| `thongtin.tex` | Tên trường, giảng viên, nhóm | Khánh | Cả nhóm |
| `chuong/01-gioi-thieu.tex` | Bài toán, phạm vi, người dùng | Khánh | Huế |
| `chuong/02-kien-truc.tex` | Kiến trúc, công nghệ, 3 VM | Hải | Khoa |
| `chuong/03-thiet-ke-csdl.tex` | ERD, quy tắc, ràng buộc | Huế | Khánh |
| `chuong/04-du-lieu-truy-van.tex` | Dữ liệu, truy vấn, view, hiệu năng | Khoa | Hải |
| `chuong/05-nghiep-vu-transaction.tex` | 3 nghiệp vụ, transaction, đồng thời | Khánh | Huế |
| `chuong/06-api-giao-dien.tex` | API, phân quyền, giao diện | Hải | Khoa |
| `chuong/07-kiem-thu.tex` | Bảng kiểm thử | Khoa gộp, cả nhóm viết | Hải |
| `chuong/08-migration-sao-luu.tex` | Migration, sao lưu, khôi phục | Huế | Khánh |
| `chuong/09-ket-luan.tex` | Kết quả, hạn chế | Khánh | Huế |
| `phuluc/a1` đến `a4` | Đóng góp cá nhân | Mỗi người một file | Khánh |

## Cách biên dịch

Trên máy (cần MiKTeX hoặc TeX Live), chạy lệnh sau **ba lần** trong thư mục `docs/report` để mục lục và số trang đúng:

```powershell
xelatex main.tex
```

Máy có cài Perl thì chỉ cần chạy một lần `latexmk -xelatex main.tex`.

Trên Overleaf: nén cả thư mục `docs` rồi tải lên (báo cáo dùng ảnh trong `docs/erd` và `docs/evidence`), chọn `report/main.tex` làm file chính và XeLaTeX làm trình biên dịch.

## Quy ước khi viết

- Khung màu xanh là hướng dẫn viết, tự ẩn ở bản nộp. Chữ đỏ `\canviet{...}` là chỗ còn thiếu: viết xong thì xóa lệnh này.
- Các số liệu đã điền sẵn lấy từ `docs/evidence`. Chạy lại mà số khác thì sửa cả hai nơi.
- Tên bảng, hàm, file: `\code{ten_bang}`. Link tới file trong repo: `\minhchung{docs/evidence/...}`. Issue và PR: `\issue{22}`, `\pr{26}`.
- Ảnh riêng của báo cáo đặt trong `img/`. Ảnh đã có trong `docs/evidence` thì gọi thẳng tên file, không chép lại.
- Trong lúc viết không commit `main.pdf`, vì mỗi người dựng ra một bản khác nhau sẽ gây xung đột. Chỉ commit ở bản nộp.
- Không chép nguyên file minh chứng vào báo cáo; tóm tắt rồi dẫn link.

## Trước khi nộp

1. Không còn `\canviet`: `git grep -n "canviet{" -- docs/report` chỉ còn dòng chú thích trong `cauhinh.tex` và các dòng trong file này.
2. Trong `main.tex`, bỏ dòng `\nhaptrue`, dùng `\nhapfalse`.
3. Trong `thongtin.tex`, đổi `\phienban` từ `main` thành tên tag bản nộp.
4. Biên dịch lại, xem hết PDF, rồi commit `main.pdf`.
