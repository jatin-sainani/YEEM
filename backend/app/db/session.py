from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import ensure_app_dirs, settings
from app.db.base import Base
from app.db import models  # noqa: F401 - ensure model metadata is registered.


ensure_app_dirs()
engine = create_engine(f"sqlite:///{settings.db_path}", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, class_=Session)


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    _ensure_schema_compatibility()


def _ensure_schema_compatibility() -> None:
    # Keep existing local DBs compatible with lightweight additive schema changes.
    with engine.begin() as connection:
        columns = {
            row[1]
            for row in connection.execute(text("PRAGMA table_info(import_batches)")).fetchall()
        }
        if "parser_warnings_json" not in columns:
            connection.execute(text("ALTER TABLE import_batches ADD COLUMN parser_warnings_json TEXT"))

        transaction_columns = {
            row[1]
            for row in connection.execute(text("PRAGMA table_info(transactions)")).fetchall()
        }
        if "is_deleted" not in transaction_columns:
            connection.execute(
                text("ALTER TABLE transactions ADD COLUMN is_deleted BOOLEAN NOT NULL DEFAULT 0")
            )
        connection.execute(
            text("CREATE INDEX IF NOT EXISTS ix_transactions_is_deleted ON transactions (is_deleted)")
        )
        if "is_split" not in transaction_columns:
            connection.execute(
                text("ALTER TABLE transactions ADD COLUMN is_split BOOLEAN NOT NULL DEFAULT 0")
            )
        if "my_split_amount" not in transaction_columns:
            connection.execute(
                text("ALTER TABLE transactions ADD COLUMN my_split_amount NUMERIC(12, 2)")
            )


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
