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


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
