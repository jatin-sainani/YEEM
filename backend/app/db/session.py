from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import ensure_app_dirs, settings
from app.db.base import Base
from app.db import models  # noqa: F401 - ensure model metadata is registered.


ensure_app_dirs()
engine = create_engine(f"sqlite:///{settings.db_path}", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, class_=Session)


def init_db() -> None:
    Base.metadata.create_all(bind=engine)


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

