"""Таблицы базы. Колонки взяты с экрана «00 Задание» макета «Вкусно».

users ──< recipes ──< tips
  └──────────────────<
"""

import datetime as dt

from sqlalchemy import Date, DateTime, ForeignKey, Index, Integer, LargeBinary, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None, microsecond=0)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)


class Recipe(Base):
    __tablename__ = "recipes"
    # Каждый запрос начинается с user_id, поэтому и индексы начинаются с него.
    __table_args__ = (
        Index("ix_recipes_user_new", "user_id", "id"),
        Index("ix_recipes_user_category", "user_id", "category"),
        Index("ix_recipes_user_date", "user_id", "date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(120))  # Название
    subtitle: Mapped[str | None] = mapped_column(String(120))  # Кухня
    category: Mapped[str | None] = mapped_column(String(40))  # Категория
    status: Mapped[str] = mapped_column(String(40), default="Легко")  # Сложность
    date: Mapped[dt.date | None] = mapped_column(Date, default=dt.date.today)  # Дата добавления
    amount: Mapped[int | None] = mapped_column(Integer)  # Минут
    description: Mapped[str | None] = mapped_column(Text)  # Приготовление
    image_url: Mapped[str | None] = mapped_column(String(500))  # Фото блюда
    # Этих двух колонок нет на экране «00 Задание», но без них не собрать макет:
    planned_at: Mapped[dt.datetime | None] = mapped_column(DateTime)  # плитка «Приготовить: в субботу, к 18:00»
    updated_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)  # «Последняя правка»

    tips: Mapped[list["Tip"]] = relationship(
        order_by="Tip.id", cascade="all, delete-orphan", passive_deletes=True
    )


class Tip(Base):
    __tablename__ = "tips"
    __table_args__ = (Index("ix_tips_recipe", "recipe_id", "id"), Index("ix_tips_user", "user_id"))

    id: Mapped[int] = mapped_column(primary_key=True)
    recipe_id: Mapped[int] = mapped_column(ForeignKey("recipes.id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    text: Mapped[str] = mapped_column(String(500))
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=utcnow)

    user: Mapped[User] = relationship(lazy="joined", innerjoin=True)

    @property
    def author(self) -> str:
        return self.user.name


class Image(Base):
    """Служебная таблица: загруженные картинки. Лежат в базе, потому что на хостинге файлы не сохраняются."""

    __tablename__ = "images"

    name: Mapped[str] = mapped_column(String(40), primary_key=True)
    data: Mapped[bytes] = mapped_column(LargeBinary)
