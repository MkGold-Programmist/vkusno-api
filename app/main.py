"""Точка входа: собирает API из частей."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from .errors import setup_errors
from .guide import setup_guide
from .hints import DESCRIPTION
from .routers import auth, recipes, upload
from .seed import prepare_database


@asynccontextmanager
async def lifespan(_app: FastAPI):
    prepare_database()
    yield


# Страницу Swagger и openapi.json создаёт guide.py, поэтому стандартные выключены.
app = FastAPI(title="Вкусно: книга рецептов", description=DESCRIPTION, version="1.1.0", lifespan=lifespan, openapi_url=None)

app.add_middleware(GZipMiddleware, minimum_size=1000)
# API открыт для любого сайта. Это безопасно: вход идёт по токену в заголовке, а не по cookie.
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"], max_age=86400)
setup_errors(app)

app.include_router(auth.router)
app.include_router(recipes.router)
app.include_router(upload.router)
setup_guide(app)
