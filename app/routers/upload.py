"""Загрузка картинки с формы и выдача картинок по адресу /uploads/..."""

import secrets

from fastapi import APIRouter, HTTPException, Response, UploadFile

from ..config import MAX_IMAGE_MB
from ..models import Image
from ..posters import draw
from ..schemas import ErrorOut, UploadOut
from ..security import DB, CurrentUser
from ..seed import RECIPES

router = APIRouter(tags=["4. Картинки"])

# Тип проверяем по первым байтам файла: расширение можно подделать.
SIGNATURES = {b"\xff\xd8\xff": ".jpg", b"\x89PNG\r\n\x1a\n": ".png"}


@router.post(
    "/upload",
    response_model=UploadOut,
    status_code=201,
    summary="Загрузить картинку",
    responses={
        400: {"model": ErrorOut, "description": "Не JPG и не PNG"},
        401: {"model": ErrorOut},
        413: {"model": ErrorOut, "description": "Больше 5 МБ"},
    },
)
def upload_image(file: UploadFile, _user: CurrentUser, db: DB):
    """**Экраны 05 и 06**, блок «Выберите изображение».

    Сначала отправь файл сюда, потом `image_url` из ответа передай при создании или изменении записи.
    """
    data = file.file.read(MAX_IMAGE_MB * 1024 * 1024 + 1)
    if len(data) > MAX_IMAGE_MB * 1024 * 1024:
        raise HTTPException(413, f"Файл больше {MAX_IMAGE_MB} МБ")
    ext = next((e for sig, e in SIGNATURES.items() if data.startswith(sig)), None)
    if ext is None:
        raise HTTPException(400, "Подойдёт только JPG или PNG")
    name = secrets.token_hex(12) + ext
    db.add(Image(name=name, data=data))
    db.commit()
    return {"image_url": f"/uploads/{name}"}


# Картинка по своему адресу никогда не меняется, поэтому браузер может хранить её год.
CACHE = {"Cache-Control": "public, max-age=31536000, immutable", "X-Content-Type-Options": "nosniff"}


@router.get("/uploads/seed/recipe-{number}.svg", include_in_schema=False)
def seed_image(number: int):
    """Обложка готовой записи."""
    if not 1 <= number <= len(RECIPES):
        raise HTTPException(404, "Картинка не найдена")
    title, _, category = RECIPES[number - 1][:3]
    return Response(draw(title, category), media_type="image/svg+xml", headers=CACHE)


@router.get("/uploads/{name}", include_in_schema=False)
def user_image(name: str, db: DB):
    """Картинка, загруженная через POST /upload."""
    image = db.get(Image, name)
    if image is None:
        raise HTTPException(404, "Картинка не найдена")
    media_type = "image/png" if name.endswith(".png") else "image/jpeg"
    return Response(image.data, media_type=media_type, headers=CACHE)
