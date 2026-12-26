"""Ошибки проверки формы на русском: { detail, errors: { поле: текст } }."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


def _text(err: dict) -> str:
    kind, ctx = err["type"], err.get("ctx") or {}
    if kind == "missing":
        return "Заполните это поле"
    if kind == "string_too_short":
        low = ctx.get("min_length", 1)
        return "Заполните это поле" if low <= 1 else f"Не меньше {low} символов"
    if kind == "string_too_long":
        return f"Не больше {ctx.get('max_length')} символов"
    if kind in ("literal_error", "enum"):
        return "Выберите значение из списка"
    if kind.startswith(("int_", "float_")):
        return "Введите целое число"
    if kind in ("greater_than_equal", "greater_than"):
        return f"Не меньше {ctx.get('ge', ctx.get('gt'))}"
    if kind in ("less_than_equal", "less_than"):
        return f"Не больше {ctx.get('le', ctx.get('lt'))}"
    if kind.startswith("datetime_"):
        return "Дата и время в формате ГГГГ-ММ-ДДTЧЧ:ММ"
    if kind.startswith("date_"):
        return "Дата в формате ГГГГ-ММ-ДД"
    if kind == "string_type":
        return "Здесь должен быть текст"
    if kind == "json_invalid":
        return "Тело запроса должно быть правильным JSON"
    if kind == "value_error":
        if "email" in err.get("msg", ""):
            return "Проверьте адрес почты"
        return str(ctx.get("error", "Проверьте это поле"))
    return "Проверьте это поле"


def setup_errors(app: FastAPI) -> None:
    @app.exception_handler(RequestValidationError)
    async def on_validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
        errors: dict[str, str] = {}
        for err in exc.errors():
            names = [str(p) for p in err["loc"] if p not in ("body", "query", "path")]
            field = names[0] if names and err["type"] != "json_invalid" else "form"
            errors.setdefault(field, _text(err))
        return JSONResponse({"detail": "Проверьте поля формы", "errors": errors}, status_code=422)
