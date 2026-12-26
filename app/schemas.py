"""Что API принимает и что отдаёт. Эти описания видны в Swagger."""

import datetime as dt
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, PlainSerializer, field_validator

Category = Literal["Завтраки", "Супы", "Горячее", "Десерты"]
Status = Literal["Легко", "Средне", "Сложно", "Для шефа"]

# Время хранится в UTC. Буква Z нужна, чтобы new Date() в браузере понял это правильно.
UtcTime = Annotated[dt.datetime, PlainSerializer(lambda v: v.isoformat() + "Z", return_type=str)]
Name = Annotated[str, Field(min_length=1, max_length=80, examples=["Алина Ким"])]
Password = Annotated[str, Field(min_length=8, max_length=128, examples=["alina12345"])]


class Input(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)


class Output(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------- Ошибки ----------
class ErrorOut(BaseModel):
    detail: str = Field(examples=["Проверьте поля формы"])


class FormErrorOut(ErrorOut):
    errors: dict[str, str] = Field(examples=[{"title": "Заполните это поле"}])


# ---------- Пользователь ----------
class RegisterIn(BaseModel):
    """Поле «Повторите пароль» сервер не ждёт: сравни его с паролем в самой форме."""

    name: Name
    email: EmailStr = Field(examples=["new@example.com"])
    password: Password

    @field_validator("name", mode="before")
    @classmethod
    def strip_name(cls, v):
        return v.strip() if isinstance(v, str) else v


class LoginIn(BaseModel):
    email: EmailStr = Field(examples=["alina@example.com"])
    password: str = Field(min_length=1, max_length=128, examples=["alina12345"])


class MeUpdate(BaseModel):
    """Отправляй только то, что меняешь. Для смены пароля нужны оба поля с паролем."""

    model_config = ConfigDict(json_schema_extra={"example": {"name": "Алина Ким"}})

    name: Name | None = None
    email: EmailStr | None = None
    current_password: str | None = Field(None, max_length=128, description="Текущий пароль")
    new_password: Password | None = Field(None, description="Новый пароль, не меньше 8 символов")

    @field_validator("name", mode="before")
    @classmethod
    def strip_name(cls, v):
        return v.strip() if isinstance(v, str) else v


class UserOut(Output):
    id: int
    name: str
    email: str
    created_at: UtcTime


class AuthOut(BaseModel):
    token: str = Field(description="Сохрани в localStorage и отправляй в заголовке Authorization")
    user: UserOut


# ---------- Рецепты ----------
class RecipeFields(Input):
    subtitle: str | None = Field(None, max_length=120, description="Кухня", examples=["Узбекская"])
    category: Category | None = Field(None, description="Категория", examples=["Горячее"])
    date: dt.date | None = Field(None, description="Дата добавления, ГГГГ-ММ-ДД", examples=["2027-01-12"])
    amount: int | None = Field(None, ge=0, le=5000, description="Минут", examples=[90])
    description: str | None = Field(None, max_length=500, description="Приготовление", examples=["Как готовить"])
    image_url: str | None = Field(
        None, max_length=500, description="Ссылка из ответа POST /upload или адрес https://", examples=[None]
    )
    planned_at: dt.datetime | None = Field(
        None, description="Когда готовить, местное время: ГГГГ-ММ-ДДTЧЧ:ММ", examples=["2027-01-16T18:00"]
    )

    @field_validator("*", mode="before")
    @classmethod
    def empty_to_none(cls, v, info):
        """Пустое поле формы приходит как "", для базы это «не заполнено»."""
        if isinstance(v, str) and not v.strip() and info.field_name != "title":
            return None
        return v

    @field_validator("image_url")
    @classmethod
    def check_image(cls, v):
        if v and not v.startswith(("/uploads/", "https://", "http://")):
            raise ValueError("Нужна ссылка из /upload или адрес https://")
        return v

    @field_validator("planned_at")
    @classmethod
    def local_time(cls, v):
        """«К 18:00» это время на часах пользователя, поэтому часовой пояс не храним."""
        return v.replace(tzinfo=None) if v else v


class RecipeCreate(RecipeFields):
    title: str = Field(min_length=1, max_length=120, description="Название", examples=["Праздничный плов"])
    status: Status = Field("Легко", description="Сложность", examples=["Средне"])

    @field_validator("status", mode="before")
    @classmethod
    def default_status(cls, v):
        return "Легко" if v in (None, "") else v


class RecipeUpdate(RecipeFields):
    """Отправляй только изменённые поля. null или "" очищает поле (кроме названия и сложности)."""

    model_config = ConfigDict(json_schema_extra={"example": {"status": "Сложно", "amount": 95}})

    title: str | None = Field(None, min_length=1, max_length=120, description="Название")
    status: Status | None = Field(None, description="Сложность")

    @field_validator("title", "status")
    @classmethod
    def not_null(cls, v):
        if v is None:
            raise ValueError("Заполните это поле")
        return v


class RecipeOut(Output):
    id: int
    title: str
    subtitle: str | None
    category: str | None
    status: str
    date: dt.date | None
    amount: int | None
    description: str | None
    image_url: str | None
    planned_at: dt.datetime | None
    updated_at: UtcTime


class TipIn(Input):
    text: str = Field(min_length=1, max_length=500, examples=["Чеснок кладите целиком, не чистите."])


class TipOut(Output):
    id: int
    text: str
    author: str = Field(examples=["Алина Ким"])
    created_at: UtcTime


class RecipeDetail(RecipeOut):
    tips: list[TipOut]


class RecipeList(BaseModel):
    items: list[RecipeOut]
    total: int = Field(description="Всего найдено", examples=[24])
    page: int = Field(examples=[1])
    pages: int = Field(description="Сколько кнопок страниц рисовать", examples=[3])
    range_from: int = Field(description="«1» в надписи «1–8 из 24»", examples=[1])
    range_to: int = Field(description="«8» в надписи «1–8 из 24»", examples=[8])


# ---------- Сводка ----------
class Progress(BaseModel):
    done: int = Field(examples=[6])
    total: int = Field(description="Цель на неделю, WEEK_GOAL в app/config.py", examples=[9])
    percent: int = Field(description="Ширина полоски, %", examples=[67])


class DayPoint(BaseModel):
    label: str = Field(description="Подпись под столбцом", examples=["пн"])
    minutes: int


class RecipeStats(BaseModel):
    total: int = Field(description="Плитка «рецепта»", examples=[24])
    average_minutes: int = Field(description="Плитка «минут в среднем»", examples=[45])
    week_count: int = Field(description="Плитка «блюд за неделю»: добавлены за последние 7 дней", examples=[6])
    progress: Progress = Field(description="Полоска «Приготовлено 6 из 9»: блюда за неделю и цель")
    chart: list[DayPoint] = Field(description="График «Минут на кухне» по дням недели, с понедельника")
    change_percent: int | None = Field(
        description="Плашка «−9%»: минуты за неделю к предыдущей. null, если сравнить не с чем", examples=[-9]
    )
    by_status: dict[str, int]
    by_category: dict[str, int]
    as_of: dt.date = Field(description="День, до которого посчитан период")


class UploadOut(BaseModel):
    image_url: str = Field(examples=["/uploads/3f2a.jpg"])
