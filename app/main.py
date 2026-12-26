"""Точка входа. Запуск: start.bat или  python -m uvicorn app.main:app --reload --port 8002"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from .config import CORS_ORIGINS, UPLOAD_DIR
from .errors import setup_errors
from .routers import auth, recipes, upload
from .seed import prepare_database

DESCRIPTION = """
Бэкенд для макета **№3 «Вкусно»**. Адреса и таблицы взяты с экрана «00 Задание».

### Как попробовать прямо здесь
1. Открой **POST /auth/login**, нажми **Execute**. Почта и пароль уже вписаны.
2. Скопируй `token` из ответа (без кавычек).
3. Нажми **Authorize** справа наверху, вставь токен, подтверди.
4. Теперь работают все запросы с замком.

### Готовый аккаунт
`alina@example.com` / `alina12345`: 24 рецепта, как в макете.

### Какой экран какой запрос вызывает
| Экран | Запрос |
|---|---|
| 01 Вход | `POST /auth/login` |
| 02 Регистрация | `POST /auth/register` |
| 03 Список | `GET /recipes` и `GET /recipes/stats` |
| 04 Просмотр | `GET /recipes/{id}`, `GET /recipes/stats`, `POST /recipes/{id}/tips` |
| 05 Создание | `POST /upload`, затем `POST /recipes` |
| 06 Редактирование | `GET /recipes/{id}`, затем `PATCH /recipes/{id}` |
| 07 Удаление | `DELETE /recipes/{id}` |
| 08 Профиль | `GET /me`, `PATCH /me`, `GET /recipes/stats` |

### Коды ошибок
| Код | Что случилось | Что показать |
|---|---|---|
| 401 | нет токена или он устарел | экран входа |
| 404 | записи нет или она чужая | «Рецепт не найден» |
| 409 | почта занята | текст из `detail` под полем «Почта» |
| 422 | ошибки в форме | тексты из `errors` под полями |

Подробные подсказки с размерами, цветами и кодом React лежат в файле **ПОДСКАЗКИ.md**.
"""


@asynccontextmanager
async def lifespan(_app: FastAPI):
    prepare_database()
    yield


app = FastAPI(
    title="Вкусно: книга рецептов",
    description=DESCRIPTION,
    version="1.0.0",
    lifespan=lifespan,
    swagger_ui_parameters={"persistAuthorization": True, "tryItOutEnabled": True, "defaultModelsExpandDepth": 0},
)

app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_methods=["*"],
    allow_headers=["*"],
)
setup_errors(app)

app.include_router(auth.router)
app.include_router(recipes.router)
app.include_router(upload.router)
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")


@app.get("/", include_in_schema=False)
def home():
    return RedirectResponse("/docs")
