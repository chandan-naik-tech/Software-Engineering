"""Database engine and session configuration supporting Neon PostgreSQL and local dev fallback."""

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from sqlalchemy.pool import NullPool
from backend.config import get_settings

settings = get_settings()


def _resolve_database_url() -> str:
    url = settings.DATABASE_URL.strip()
    if not url:
        return settings.DEV_FALLBACK_URL
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql+psycopg2://", 1)
    elif url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg2://", 1)
    return url


DATABASE_URL = _resolve_database_url()
IS_POSTGRES = DATABASE_URL.startswith("postgresql")

engine_kwargs: dict = {"pool_pre_ping": True}
if IS_POSTGRES:
    if settings.IS_VERCEL:
        # Vercel serverless functions should not hold long-lived pooled connections across freezes
        engine_kwargs.update({"poolclass": NullPool})
    else:
        engine_kwargs.update({"pool_recycle": 45, "pool_size": 5, "max_overflow": 10})
else:
    engine_kwargs.update({"connect_args": {"check_same_thread": False}})

engine = create_engine(DATABASE_URL, **engine_kwargs)

if not IS_POSTGRES:
    @event.listens_for(engine, "connect")
    def _enable_sqlite_fk(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Declarative base for ORM models."""


def get_db():
    """FastAPI dependency yielding a scoped DB session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        try:
            db.close()
        except Exception:
            pass


def init_db() -> None:
    """Create tables if they do not exist (and apply PostgreSQL FTS columns when on Neon)."""
    from backend.db import models  # noqa: F401
    if IS_POSTGRES:
        from pathlib import Path
        from sqlalchemy import text
        sql_path = Path(__file__).resolve().parent / "migrations" / "001_init.sql"
        raw_sql = sql_path.read_text(encoding="utf-8")
        with engine.begin() as conn:
            for stmt in [s.strip() for s in raw_sql.split(";") if s.strip()]:
                conn.execute(text(stmt))
    else:
        Base.metadata.create_all(bind=engine)
