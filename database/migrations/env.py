"""Mục đích: Alembic tự chạy file này mỗi khi gọi lệnh alembic, để kết nối CSDL theo DATABASE_URL
và áp dụng các file trong versions/. Migration viết bằng SQL thuần (không dùng autogenerate)."""
import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

# Đọc cấu hình từ alembic.ini và bật ghi log
config = context.config
if config.config_file_name:
    fileConfig(config.config_file_name)


# Lấy chuỗi kết nối và chọn driver psycopg 3
def _url() -> str:
    url = os.environ["DATABASE_URL"]
    return url.replace("postgresql://", "postgresql+psycopg://", 1) if url.startswith("postgresql://") else url


# Chế độ offline: chỉ in ra SQL, không kết nối CSDL
def run_migrations_offline():
    context.configure(url=_url(), literal_binds=True, dialect_opts={"paramstyle": "named"})
    with context.begin_transaction():
        context.run_migrations()


# Chế độ online: kết nối và chạy migration thật
def run_migrations_online():
    engine = create_engine(_url(), poolclass=pool.NullPool)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=None)
        with context.begin_transaction():      # PostgreSQL có DDL trong transaction: lỗi thì rollback cả migration
            context.run_migrations()


# Chọn chế độ theo lệnh alembic đang chạy
if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
