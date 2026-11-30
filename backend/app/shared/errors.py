"""Manejo centralizado de errores en español (HU-05 / HU-13): siempre {"detail": "..."}.

`registrar_manejadores(app)` instala en FastAPI los manejadores de:
- errores de validación de Pydantic (422) con mensajes en español,
- HTTPException (traduce los textos estándar de Starlette),
- errores de SQL Server (pyodbc) → 400/409/503 vía `traducir_error_sql`,
- cualquier otra excepción → 500 con un mensaje genérico.
"""

import logging
from typing import Any

import pyodbc
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config.database import traducir_error_sql

logger = logging.getLogger("ayni")


def _campo(loc: tuple[Any, ...]) -> str:
    partes = [str(p) for p in loc if p not in ("body", "query", "path", "header")]
    if not partes:
        return ""
    nombre = partes[0].replace("_", " ")
    if len(partes) > 1:
        detalle = " → ".join(
            f"ítem {int(p) + 1}" if p.isdigit() else p.replace("_", " ") for p in partes[1:]
        )
        nombre = f"{nombre} ({detalle})"
    return nombre


def _traducir_error(err: dict[str, Any]) -> str:
    tipo = err.get("type", "")
    ctx = err.get("ctx") or {}
    campo = _campo(tuple(err.get("loc", ())))
    etiqueta = f"El campo «{campo}»" if campo else "El dato enviado"

    if tipo == "value_error":
        mensaje = str(err.get("msg", ""))
        return mensaje.removeprefix("Value error, ").strip() or f"{etiqueta} no es válido."
    if tipo == "assertion_error":
        return str(err.get("msg", "")).removeprefix("Assertion failed, ").strip()

    plantillas = {
        "missing": f"{etiqueta} es obligatorio.",
        "string_too_short": f"{etiqueta} debe tener al menos {ctx.get('min_length')} caracteres.",
        "string_too_long": f"{etiqueta} debe tener como máximo {ctx.get('max_length')} caracteres.",
        "string_type": f"{etiqueta} debe ser un texto.",
        "string_pattern_mismatch": f"{etiqueta} tiene un formato no válido.",
        "greater_than": f"{etiqueta} debe ser mayor que {ctx.get('gt')}.",
        "greater_than_equal": f"{etiqueta} debe ser mayor o igual que {ctx.get('ge')}.",
        "less_than": f"{etiqueta} debe ser menor que {ctx.get('lt')}.",
        "less_than_equal": f"{etiqueta} debe ser menor o igual que {ctx.get('le')}.",
        "int_parsing": f"{etiqueta} debe ser un número entero.",
        "int_type": f"{etiqueta} debe ser un número entero.",
        "int_from_float": f"{etiqueta} debe ser un número entero (sin decimales).",
        "float_parsing": f"{etiqueta} debe ser un número válido.",
        "float_type": f"{etiqueta} debe ser un número válido.",
        "decimal_parsing": f"{etiqueta} debe ser un número válido.",
        "decimal_type": f"{etiqueta} debe ser un número válido.",
        "decimal_max_places": f"{etiqueta} admite como máximo {ctx.get('decimal_places')} decimales.",
        "decimal_max_digits": f"{etiqueta} tiene demasiados dígitos.",
        "bool_parsing": f"{etiqueta} debe ser verdadero o falso.",
        "bool_type": f"{etiqueta} debe ser verdadero o falso.",
        "date_parsing": f"{etiqueta} debe ser una fecha válida con formato AAAA-MM-DD.",
        "date_from_datetime_parsing": f"{etiqueta} debe ser una fecha válida con formato AAAA-MM-DD.",
        "date_type": f"{etiqueta} debe ser una fecha válida con formato AAAA-MM-DD.",
        "literal_error": f"{etiqueta} debe ser uno de los siguientes valores: {ctx.get('expected')}.",
        "enum": f"{etiqueta} debe ser uno de los siguientes valores: {ctx.get('expected')}.",
        "list_type": f"{etiqueta} debe ser una lista.",
        "too_long": f"{etiqueta} tiene demasiados elementos (máximo {ctx.get('max_length')}).",
        "model_type": "El cuerpo de la solicitud debe ser un objeto JSON.",
        "dict_type": "El cuerpo de la solicitud debe ser un objeto JSON.",
        "json_invalid": "El cuerpo de la solicitud no es un JSON válido.",
        "extra_forbidden": f"{etiqueta} no está permitido.",
    }
    return plantillas.get(tipo, f"{etiqueta} tiene un valor no válido.")


async def manejar_validacion(_: Request, exc: RequestValidationError) -> JSONResponse:
    errores = []
    for err in exc.errors():
        errores.append({"campo": _campo(tuple(err.get("loc", ()))) or None, "mensaje": _traducir_error(err)})
    mensajes = list(dict.fromkeys(e["mensaje"] for e in errores))
    return JSONResponse(
        status_code=422,
        content={"detail": " ".join(mensajes) or "Los datos enviados no son válidos.", "errores": errores},
    )


_TRADUCCIONES_HTTP = {
    "Not Found": "El recurso solicitado no existe.",
    "Method Not Allowed": "Método HTTP no permitido para este recurso.",
    "Not authenticated": "Debe iniciar sesión para acceder a este recurso.",
    "Internal Server Error": "Ocurrió un error interno. Intente nuevamente.",
}


async def manejar_http(_: Request, exc: StarletteHTTPException) -> JSONResponse:
    detalle = exc.detail
    if isinstance(detalle, str):
        detalle = _TRADUCCIONES_HTTP.get(detalle, detalle)
    return JSONResponse(status_code=exc.status_code, content={"detail": detalle}, headers=getattr(exc, "headers", None))


async def manejar_pyodbc(_: Request, exc: pyodbc.Error) -> JSONResponse:
    http_exc = traducir_error_sql(exc)
    return JSONResponse(status_code=http_exc.status_code, content={"detail": http_exc.detail})


async def manejar_generico(_: Request, exc: Exception) -> JSONResponse:
    logger.exception("Error no controlado: %s", exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Ocurrió un error inesperado en el servidor. Intente nuevamente en unos minutos."},
    )


def registrar_manejadores(app: FastAPI) -> None:
    app.add_exception_handler(RequestValidationError, manejar_validacion)
    app.add_exception_handler(StarletteHTTPException, manejar_http)
    app.add_exception_handler(pyodbc.Error, manejar_pyodbc)
    app.add_exception_handler(Exception, manejar_generico)
