"""Подключение к SQLite и настройки скорости."""

from collections.abc import Iterator

from sqlalchemy import URL, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import DB_PATH

engine = create_engine(URL.create("sqlite", database=str(DB_PATH)), connect_args={"check_same_thread": False})


@event.listens_for(engine, "connect")
def _setup_connection(conn, _record) -> None:
    cur = conn.cursor()
    cur.execute("PRAGMA foreign_keys = ON")  # без этого не работает каскадное удаление
    cur.execute("PRAGMA journal_mode = WAL")  # чтение не ждёт запись
    cur.execute("PRAGMA synchronous = NORMAL")  # быстрее запись, для WAL безопасно
    cur.execute("PRAGMA busy_timeout = 5000")
    cur.close()
    # Обычный lower() в SQLite не понимает кириллицу: «Сталкер» не нашёлся бы по «сталкер».
    conn.create_function("lower", 1, lambda s: s.lower() if isinstance(s, str) else s, deterministic=True)


SessionLocal = sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Iterator[Session]:
    with SessionLocal() as db:
        yield db
