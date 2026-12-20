# Mục đích: phiên bản 3 của CSDL, thêm bảng attachments để lưu thông tin các tệp đính kèm.
"""Tệp đính kèm cho hồ sơ đăng ký/sang tên và yêu cầu bồi thường (nội dung lưu trên đĩa, bảng chỉ giữ siêu dữ liệu).

Revision ID: 0003
Revises: 0002
"""
from alembic import op

# Mã phiên bản này và phiên bản liền trước
revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


# Tạo bảng tệp đính kèm, mỗi tệp thuộc đúng một hồ sơ hoặc một yêu cầu
def upgrade():
    op.execute("""
        CREATE TABLE attachments (
            attachment_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            request_id    BIGINT REFERENCES registration_requests(request_id),
            claim_id      BIGINT REFERENCES insurance_claims(claim_id),
            uploaded_by   BIGINT NOT NULL REFERENCES users(user_id),
            original_name VARCHAR(255) NOT NULL,
            content_type  VARCHAR(100) NOT NULL,
            size_bytes    INT NOT NULL,
            storage_name  VARCHAR(64) NOT NULL UNIQUE,
            created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
            CONSTRAINT ck_attach_size CHECK (size_bytes > 0),
            CONSTRAINT ck_attach_one_parent CHECK ((request_id IS NOT NULL)::int + (claim_id IS NOT NULL)::int = 1)
        )""")
    # Index giúp tìm tệp theo hồ sơ và theo yêu cầu bồi thường
    op.execute("CREATE INDEX ix_attach_request ON attachments (request_id) WHERE request_id IS NOT NULL")
    op.execute("CREATE INDEX ix_attach_claim   ON attachments (claim_id)   WHERE claim_id IS NOT NULL")


# Xóa bảng tệp đính kèm
def downgrade():
    op.execute("DROP TABLE attachments")
