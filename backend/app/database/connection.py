from contextlib import contextmanager
import threading
from typing import Generator, Iterable

from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    pass


def _build_engine():
    settings = get_settings()
    url = settings.sqlalchemy_database_url
    if settings.is_sqlite:
        connect_args = {"check_same_thread": False, "timeout": 30}
    elif url.startswith("postgresql+psycopg"):
        connect_args = {"prepare_threshold": None}
    else:
        connect_args = {}
    engine = create_engine(
        url,
        connect_args=connect_args,
        pool_pre_ping=not settings.is_sqlite,
        future=True,
    )

    if settings.is_sqlite:
        @event.listens_for(engine, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON;")
            cursor.execute("PRAGMA journal_mode=WAL;")
            cursor.execute("PRAGMA busy_timeout=10000;")
            cursor.close()

    return engine


engine = _build_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

# In-process lock used only on SQLite to complement BEGIN IMMEDIATE and avoid thread contention
_sqlite_conversation_lock = threading.RLock()


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def transactional_user_pair_lock(db: Session, user_ids: Iterable[str]):
    """
    Acquire deterministic row-level locks on the pair of user records.
    - On PostgreSQL (Supabase): SELECT ... FOR UPDATE ordered by user_id prevents deadlocks and
      eliminates race conditions when two requests simultaneously try to activate a 4th conversation.
    - On SQLite: acquires an in-process RLock + ensures write transaction serialization.
    """
    from app.database.models import User  # local import avoids circular dependency

    ordered_ids = sorted(set(user_ids))
    dialect = db.bind.dialect.name if db.bind else "sqlite"

    if dialect == "sqlite":
        with _sqlite_conversation_lock:
            if db.in_transaction():
                db.commit()
            db.connection().exec_driver_sql("BEGIN IMMEDIATE")
            try:
                yield
            except Exception:
                db.rollback()
                raise
    else:
        # PostgreSQL / standard SQL row-level locking
        stmt = select(User).where(User.id.in_(ordered_ids)).order_by(User.id).with_for_update()
        db.execute(stmt).scalars().all()
        yield
