"""Регистрация, вход и профиль."""

from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from ..models import User
from ..schemas import AuthOut, ErrorOut, FormErrorOut, LoginIn, MeUpdate, RegisterIn, UserOut
from ..security import DB, CurrentUser, create_token, hash_password, verify_password

router = APIRouter()

EMAIL_TAKEN = HTTPException(409, "Эта почта уже занята")
_FAKE_HASH = hash_password("нет такого пользователя")


@router.post(
    "/auth/register",
    response_model=AuthOut,
    status_code=201,
    tags=["1. Вход"],
    summary="Регистрация",
    responses={409: {"model": ErrorOut, "description": "Почта занята"}, 422: {"model": FormErrorOut}},
)
def register(data: RegisterIn, db: DB):
    """**Экран 02.** Создаёт аккаунт и сразу отдаёт `token`: второй раз входить не нужно."""
    user = User(name=data.name, email=data.email.lower(), password_hash=hash_password(data.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        raise EMAIL_TAKEN from None
    return {"token": create_token(user.id), "user": user}


@router.post(
    "/auth/login",
    response_model=AuthOut,
    tags=["1. Вход"],
    summary="Вход",
    responses={401: {"model": ErrorOut, "description": "Неверная почта или пароль"}, 422: {"model": FormErrorOut}},
)
def login(data: LoginIn, db: DB):
    """**Экран 01.** Готовый аккаунт уже подставлен в пример: просто нажми Execute.

    Потом скопируй `token` из ответа, нажми **Authorize** наверху и вставь его туда.
    """
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    # Пароль проверяем всегда, чтобы по времени ответа нельзя было узнать, есть ли такая почта.
    ok = verify_password(data.password, user.password_hash if user else _FAKE_HASH)
    if user is None or not ok:
        raise HTTPException(401, "Неверная почта или пароль")
    return {"token": create_token(user.id), "user": user}


@router.get(
    "/me",
    response_model=UserOut,
    tags=["2. Профиль"],
    summary="Кто вошёл",
    responses={401: {"model": ErrorOut}},
)
def get_me(user: CurrentUser):
    """**Экран 08** и проверка сессии: вызови при запуске сайта. Пришёл 401, значит показывай вход."""
    return user


@router.patch(
    "/me",
    response_model=UserOut,
    tags=["2. Профиль"],
    summary="Изменить имя, почту или пароль",
    responses={
        400: {"model": ErrorOut, "description": "Текущий пароль неверный"},
        401: {"model": ErrorOut},
        409: {"model": ErrorOut, "description": "Почта занята"},
        422: {"model": FormErrorOut},
    },
)
def update_me(data: MeUpdate, user: CurrentUser, db: DB):
    """**Экран 08.** Один запрос на две формы:

    - «Личные данные»: `{ "name": "...", "email": "..." }`
    - «Смена пароля»: `{ "current_password": "...", "new_password": "..." }`
    """
    if data.new_password:
        if not data.current_password or not verify_password(data.current_password, user.password_hash):
            raise HTTPException(400, "Текущий пароль неверный")
        user.password_hash = hash_password(data.new_password)
    if data.name:
        user.name = data.name
    if data.email:
        user.email = data.email.lower()
    try:
        db.commit()
    except IntegrityError:
        raise EMAIL_TAKEN from None
    return user
