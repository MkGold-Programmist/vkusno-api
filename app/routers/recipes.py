"""Рецепты: список, сводка, просмотр, создание, изменение, удаление, советы."""

import datetime as dt
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import func, or_, select

from ..config import PAGE_SIZE, WEEK_GOAL
from ..models import Recipe, Tip
from ..schemas import (
    Category,
    ErrorOut,
    FormErrorOut,
    RecipeCreate,
    RecipeDetail,
    RecipeList,
    RecipeStats,
    RecipeUpdate,
    TipIn,
    TipOut,
    Status,
)
from ..security import DB, CurrentUser

router = APIRouter(prefix="/recipes", tags=["3. Рецепты"], responses={401: {"model": ErrorOut}})

NOT_FOUND = {404: {"model": ErrorOut, "description": "Нет такого рецепта или он чужой"}}
BAD_FORM = {422: {"model": FormErrorOut, "description": "Ошибки в полях формы"}}

SORTS = {
    "new": (Recipe.id.desc(),),
    "old": (Recipe.id.asc(),),
    "title": (func.lower(Recipe.title), Recipe.id),
    "date": (Recipe.date.desc().nulls_last(), Recipe.id.desc()),
    "amount": (Recipe.amount.desc().nulls_last(), Recipe.id.desc()),
}


def get_own(db: DB, user_id: int, recipe_id: int) -> Recipe:
    """Рецепт ищем сразу вместе с владельцем: чужая запись выглядит как несуществующая."""
    recipe = db.scalar(select(Recipe).where(Recipe.id == recipe_id, Recipe.user_id == user_id))
    if recipe is None:
        raise HTTPException(404, "Рецепт не найден")
    return recipe


@router.get("", response_model=RecipeList, summary="Список с поиском, фильтром, сортировкой и страницами", responses=BAD_FORM)
def list_recipes(
    user: CurrentUser,
    db: DB,
    q: Annotated[str, Query(max_length=100, description="Поиск по названию и кухне, регистр не важен")] = "",
    category: Annotated[Category | Literal[""], Query(description="Категория. Пусто = кнопка «Все»")] = "",
    status: Annotated[Status | Literal[""], Query(description="Сложность. Пусто = любая")] = "",
    sort: Annotated[
        Literal["new", "old", "title", "date", "amount"],
        Query(description="new «Сначала новые», old «Сначала старые», title «По названию», "
              "date «По дате добавления», amount «По времени готовки»"),
    ] = "new",
    page: Annotated[int, Query(ge=1)] = 1,
    limit: Annotated[int, Query(ge=1, le=50, description="Сколько записей на странице")] = PAGE_SIZE,
):
    """**Экран 03.** Первый рецепт из `items` рисуй большой карточкой, остальные семь маленькими.

    Если страницы с таким номером уже нет (удалили последний рецепт), придёт последняя существующая.
    """
    where = [Recipe.user_id == user.id]
    if text := q.strip().lower():
        where.append(or_(
            func.lower(Recipe.title).contains(text, autoescape=True),
            func.lower(Recipe.subtitle).contains(text, autoescape=True),
        ))
    if category:
        where.append(Recipe.category == category)
    if status:
        where.append(Recipe.status == status)

    total = db.scalar(select(func.count()).select_from(Recipe).where(*where))
    pages = max(1, -(-total // limit))
    page = min(page, pages)
    start = (page - 1) * limit
    items = db.scalars(select(Recipe).where(*where).order_by(*SORTS[sort]).limit(limit).offset(start)).all()
    return {
        "items": items,
        "total": total,
        "page": page,
        "pages": pages,
        "range_from": start + 1 if items else 0,
        "range_to": start + len(items),
    }


@router.get("/stats", response_model=RecipeStats, summary="Цифры и график")
def recipe_stats(
    user: CurrentUser,
    db: DB,
    as_of: Annotated[
        dt.date | None, Query(description="Считать до этого дня. Без него: до последнего добавленного рецепта")
    ] = None,
):
    """**Экраны 03, 04 и 08:** плитки, полоска «Приготовлено 6 из 9» и график.

    Неделя считается от последнего добавленного рецепта, а не от сегодня: так плитки не обнуляются,
    если неделю ничего не добавлять. Нужен счёт от сегодня? Передай `as_of` с сегодняшней датой.
    """
    mine = Recipe.user_id == user.id
    by_status = {"Легко": 0, "Средне": 0, "Сложно": 0, "Для шефа": 0}
    by_category = {"Завтраки": 0, "Супы": 0, "Горячее": 0, "Десерты": 0}
    rows = db.execute(
        select(Recipe.status, Recipe.category, func.count()).where(mine).group_by(Recipe.status, Recipe.category)
    )
    for status, category, count in rows:
        by_status[status] += count
        if category:
            by_category[category] += count
    average = db.scalar(select(func.avg(Recipe.amount)).where(mine))

    # Одна строка на день: сколько минут и сколько блюд
    days = db.execute(
        select(Recipe.date, func.coalesce(func.sum(Recipe.amount), 0), func.count())
        .where(mine, Recipe.date.is_not(None))
        .group_by(Recipe.date)
    ).all()
    if as_of is None:
        as_of = max((day for day, _, _ in days), default=dt.date.today())
    by_weekday = [0] * 7
    week = before = week_count = 0
    for day, minutes, count in days:
        ago = (as_of - day).days
        if ago < 0:
            continue
        by_weekday[day.weekday()] += minutes
        if ago < 7:
            week += minutes
            week_count += count
        elif ago < 14:
            before += minutes
    return {
        "total": sum(by_status.values()),
        "average_minutes": round(average or 0),
        "week_count": week_count,
        "progress": {
            "done": week_count, "total": WEEK_GOAL, "percent": min(100, round(week_count * 100 / WEEK_GOAL))
        },
        "chart": [
            {"label": label, "minutes": minutes}
            for label, minutes in zip(("пн", "вт", "ср", "чт", "пт", "сб", "вс"), by_weekday)
        ],
        "change_percent": round((week - before) * 100 / before) if before else None,
        "by_status": by_status,
        "by_category": by_category,
        "as_of": as_of,
    }


@router.get("/{recipe_id}", response_model=RecipeDetail, summary="Один рецепт с советами", responses=NOT_FOUND)
def get_recipe(recipe_id: int, user: CurrentUser, db: DB):
    """**Экраны 04 и 06.** Советы уже внутри, отдельный запрос не нужен."""
    return get_own(db, user.id, recipe_id)


@router.post("", response_model=RecipeDetail, status_code=201, summary="Добавить рецепт", responses=BAD_FORM)
def create_recipe(data: RecipeCreate, user: CurrentUser, db: DB):
    """**Экран 05.** Обязательно только `title`. Пустые поля можно отправлять как `""`.

    Без даты сервер поставит сегодняшнюю.
    """
    recipe = Recipe(user_id=user.id, **data.model_dump())
    recipe.date = recipe.date or dt.date.today()
    db.add(recipe)
    db.commit()
    return recipe


@router.patch("/{recipe_id}", response_model=RecipeDetail, summary="Изменить рецепт", responses=NOT_FOUND | BAD_FORM)
def update_recipe(recipe_id: int, data: RecipeUpdate, user: CurrentUser, db: DB):
    """**Экран 06.** Можно прислать одно поле, остальные не изменятся."""
    recipe = get_own(db, user.id, recipe_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(recipe, field, value)
    db.commit()
    return recipe


@router.delete("/{recipe_id}", status_code=204, summary="Удалить рецепт", responses=NOT_FOUND)
def delete_recipe(recipe_id: int, user: CurrentUser, db: DB):
    """**Экран 07.** Советы удалятся вместе с рецептом. Ответ пустой (204): не вызывай `res.json()`."""
    db.delete(get_own(db, user.id, recipe_id))
    db.commit()


@router.post(
    "/{recipe_id}/tips",
    response_model=TipOut,
    status_code=201,
    summary="Добавить совет",
    responses=NOT_FOUND | BAD_FORM,
)
def add_tip(recipe_id: int, data: TipIn, user: CurrentUser, db: DB):
    """**Экран 04**, поле «Добавить совет». Ответ добавь в конец списка на экране."""
    get_own(db, user.id, recipe_id)
    tip = Tip(recipe_id=recipe_id, user_id=user.id, text=data.text)
    db.add(tip)
    db.commit()
    return tip
