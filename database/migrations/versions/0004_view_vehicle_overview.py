# Mục đích: tạo view v_vehicle_overview (tình trạng tổng hợp của xe) bằng cách nạp views/v_vehicle_overview.sql.
"""View v_vehicle_overview: chủ hiện hành, bảo hiểm, vi phạm chưa nộp, hồ sơ đang xử lý.

Nội dung view nằm trong views/v_vehicle_overview.sql (nguồn duy nhất, giữ nguyên); file này chỉ nạp nó.
CREATE OR REPLACE VIEW nên chạy lại nhiều lần không lỗi.

Revision ID: 0004
Revises: 0003
"""
from pathlib import Path

from alembic import op

# Mã phiên bản này và phiên bản liền trước
revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

# Đường dẫn tới file SQL của view
VIEW_SQL = Path(__file__).resolve().parents[2] / "views" / "v_vehicle_overview.sql"


# Tạo (hoặc thay thế) view
def upgrade():
    # Dùng con trỏ DBAPI thô như 0001: tránh việc SQLAlchemy hiểu nhầm ký tự % hay : trong file SQL là tham số.
    cur = op.get_bind().connection.cursor()
    cur.execute(VIEW_SQL.read_text(encoding="utf-8"))


# Xóa view
def downgrade():
    op.execute("DROP VIEW IF EXISTS v_vehicle_overview")
