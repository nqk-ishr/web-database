# Mục đích: tạo 2 chỉ mục hiệu năng cho bảng violations bằng cách nạp indexes/perf_indexes.sql.
"""Hai chỉ mục hiệu năng cho violations: ix_vio_vehicle_time, ix_vio_unpaid_vehicle.

Nội dung nằm trong indexes/perf_indexes.sql (nguồn duy nhất, giữ nguyên); file này chỉ nạp nó.
Muốn đo EXPLAIN "trước" khi có chỉ mục thì dừng ở 0004: alembic upgrade 0004.

Revision ID: 0005
Revises: 0004
"""
from pathlib import Path

from alembic import op

# Mã phiên bản này và phiên bản liền trước
revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

# Đường dẫn tới file SQL của các chỉ mục
INDEX_SQL = Path(__file__).resolve().parents[2] / "indexes" / "perf_indexes.sql"


# Tạo 2 chỉ mục rồi ANALYZE (do file SQL làm)
def upgrade():
    bind = op.get_bind()
    # Chỉ mục có thể đã được tạo tay trước đây (psql -f perf_indexes.sql): đủ cả hai thì không làm gì.
    have = bind.exec_driver_sql(
        "SELECT count(*) FROM pg_indexes WHERE schemaname = 'public' "
        "AND indexname IN ('ix_vio_vehicle_time', 'ix_vio_unpaid_vehicle')"
    ).scalar()
    if have == 2:
        return
    # Chỉ có một trong hai thì xóa đi để file SQL (CREATE INDEX không có IF NOT EXISTS) chạy trọn vẹn.
    op.execute("DROP INDEX IF EXISTS ix_vio_unpaid_vehicle, ix_vio_vehicle_time")
    cur = bind.connection.cursor()
    cur.execute(INDEX_SQL.read_text(encoding="utf-8"))


# Xóa 2 chỉ mục
def downgrade():
    op.execute("DROP INDEX IF EXISTS ix_vio_unpaid_vehicle, ix_vio_vehicle_time")
