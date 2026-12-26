"""Подключение к базе: SQLite на компьютере, PostgreSQL на хостинге."""

from collections.abc import Iterator

from sqlalchemy import URL, NullPool, create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import DATABASE_URL, DB_PATH


def _postgres_url() -> URL:
    """Приводит ссылку из Neon или Supabase к виду, который понимает драйвер psycopg."""
    url = make_url(DATABASE_URL).set(drivername="postgresql+psycopg")
    allowed = {"sslmode", "channel_binding", "options"}  # остальное (pgbouncer, supa) драйвер не знает
    return url.set(query={k: v for k, v in url.query.items() if k in allowed})


if DATABASE_URL:
    # На Vercel копий сервера много, поэтому соединения не копим: их держит пул на стороне базы.
    engine = create_engine(_postgres_url(), poolclass=NullPool, connect_args={"prepare_threshold": None})
else:
    engine = create_engine(URL.create("sqlite", database=str(DB_PATH)), connect_args={"check_same_thread": False})


def _setup_sqlite(conn, _record) -> None:
    cur = conn.cursor()
    cur.execute("PRAGMA foreign_keys = ON")  # без этого не работает каскадное удаление
    cur.execute("PRAGMA journal_mode = WAL")  # чтение не ждёт запись
    cur.execute("PRAGMA synchronous = NORMAL")  # быстрее запись, для WAL безопасно
    cur.execute("PRAGMA busy_timeout = 5000")
    cur.close()
    # Обычный lower() в SQLite не понимает кириллицу: «Сталкер» не нашёлся бы по «сталкер».
    conn.create_function("lower", 1, lambda s: s.lower() if isinstance(s, str) else s, deterministic=True)


if engine.dialect.name == "sqlite":
    event.listen(engine, "connect", _setup_sqlite)


SessionLocal = sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Iterator[Session]:
    with SessionLocal() as db:
        yield db
