"""Страница Swagger и готовые файлы для фронтенда. Адрес API подставляется в примеры сам."""

import json

from fastapi import FastAPI, HTTPException, Request
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import PlainTextResponse, RedirectResponse, Response

from .config import BASE_DIR
from .hints import EXAMPLES

PLACEHOLDER = "https://АДРЕС-API"
FILES = ("api.js", "store.js", "authSlice.js", "recipesSlice.js", "format.js")


def _address(request: Request) -> str:
    """Адрес, по которому открыли API. На хостинге настоящий протокол лежит в x-forwarded-proto."""
    scheme = request.headers.get("x-forwarded-proto", request.url.scheme).split(",")[0].strip()
    return f"{scheme}://{request.url.netloc}"


def setup_guide(app: FastAPI) -> None:
    def schema() -> dict:
        if app.openapi_schema is None:
            app.openapi()
            for (method, path), example in EXAMPLES.items():
                app.openapi_schema["paths"][path][method]["description"] += example
        return app.openapi_schema

    @app.get("/openapi.json", include_in_schema=False)
    def openapi_json(request: Request):
        text = json.dumps(schema(), ensure_ascii=False)
        address = json.dumps(_address(request), ensure_ascii=False)[1:-1]
        return Response(text.replace(PLACEHOLDER, address), media_type="application/json")

    @app.get("/docs", include_in_schema=False)
    def docs():
        return get_swagger_ui_html(
            openapi_url="/openapi.json",
            title=app.title,
            swagger_ui_parameters={
                "persistAuthorization": True,
                "tryItOutEnabled": True,
                "defaultModelsExpandDepth": 0,
            },
        )

    @app.get("/files/{name}", include_in_schema=False)
    def frontend_file(name: str, request: Request):
        """Файл из папки react/, в котором уже вписан адрес этого API."""
        if name not in FILES:
            raise HTTPException(404, "Файл не найден")
        text = (BASE_DIR / "react" / name).read_text(encoding="utf-8")
        return PlainTextResponse(text.replace(PLACEHOLDER, _address(request)))

    @app.get("/", include_in_schema=False)
    def home():
        return RedirectResponse("/docs")
