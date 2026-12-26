"""Загрузка картинки с формы создания и редактирования."""

import secrets

from fastapi import APIRouter, HTTPException, UploadFile

from ..config import MAX_IMAGE_MB, UPLOAD_DIR
from ..schemas import ErrorOut, UploadOut
from ..security import CurrentUser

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
def upload_image(file: UploadFile, _user: CurrentUser):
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
    (UPLOAD_DIR / name).write_bytes(data)
    return {"image_url": f"/uploads/{name}"}
