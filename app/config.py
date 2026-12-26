"""Настройки проекта. Всё, что можно менять, собрано здесь."""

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
    """Секрет из .env, а если его нет, то из файла .secret_key (создаётся сам)."""
    if key := os.getenv("SECRET_KEY"):
        return key
    path = BASE_DIR / ".secret_key"
    if not path.exists():
        path.write_text(secrets.token_hex(32), encoding="utf-8")
    return path.read_text(encoding="utf-8").strip()


_load_env()

DB_PATH = Path(os.getenv("DB_PATH") or BASE_DIR / "vkusno.db")
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR") or BASE_DIR / "uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

SECRET_KEY = _secret_key()
TOKEN_DAYS = 7  # сколько дней живёт вход

CORS_ORIGINS = [o.strip().rstrip("/") for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]

PAGE_SIZE = 8  # в макете «1–8 из 24»
WEEK_GOAL = 9  # цель на неделю: «Приготовлено 6 из 9»
MAX_IMAGE_MB = 5  # в макете «JPG или PNG, до 5 МБ»
