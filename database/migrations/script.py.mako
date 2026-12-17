## Mục đích: khuôn mẫu để Alembic sinh ra file migration mới khi chạy lệnh "alembic revision".
"""${message}

Revision ID: ${up_revision}
Revises: ${down_revision | comma,n}
"""
from alembic import op

# Mã phiên bản này và phiên bản liền trước
revision = ${repr(up_revision)}
down_revision = ${repr(down_revision)}
branch_labels = None
depends_on = None


# Áp dụng thay đổi
def upgrade():
    ${upgrades if upgrades else "pass"}


# Hoàn tác thay đổi
def downgrade():
    ${downgrades if downgrades else "pass"}
