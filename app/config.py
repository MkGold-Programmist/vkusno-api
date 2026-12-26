"""Настройки проекта. Всё, что можно менять, собрано здесь."""

import hashlib
import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_env() -> None:
    """Читает файл .env, если он есть (без лишних библиотек)."""
    path = BASE_DIR / ".env"
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())


def _secret_key() -> str:
    """Секрет из SECRET_KEY, а если его нет, то из файла .secret_key (создаётся сам)."""
    if key := os.getenv("SECRET_KEY"):
        return key
    if DATABASE_URL:  # на хостинге секрет должен быть одинаковым у всех копий сервера
        return hashlib.sha256(f"token:{DATABASE_URL}".encode()).hexdigest()
    if ON_VERCEL:
        return secrets.token_hex(32)
    path = BASE_DIR / ".secret_key"
    if not path.exists():
        path.write_text(secrets.token_hex(32), encoding="utf-8")
    return path.read_text(encoding="utf-8").strip()


_load_env()

# На Vercel папка проекта только для чтения, писать можно лишь во временную /tmp.
ON_VERCEL = bool(os.getenv("VERCEL"))

# Есть DATABASE_URL: работаем с PostgreSQL (Neon, Supabase). Нет: с файлом SQLite.
DATABASE_URL = os.getenv("DATABASE_URL") or os.getenv("POSTGRES_URL") or ""
DB_PATH = Path(os.getenv("DB_PATH") or (Path("/tmp") if ON_VERCEL else BASE_DIR) / "vkusno.db")

SECRET_KEY = _secret_key()
TOKEN_DAYS = 7  # сколько дней живёт вход

CORS_ORIGINS = [o.strip().rstrip("/") for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]

PAGE_SIZE = 8  # в макете «1–8 из 24»
WEEK_GOAL = 9  # цель на неделю: «Приготовлено 6 из 9»
MAX_IMAGE_MB = 5  # в макете «JPG или PNG, до 5 МБ»
