"""Rutas de sistema: información de la API y comprobaciones de salud (API y SQL Server)."""

import logging
from typing import Any

import pyodbc
from fastapi import APIRouter, HTTPException, status

from app.config.database import consultar_uno, obtener_conexion, traducir_error_sql
from app.config.settings import settings

logger = logging.getLogger("ayni")
router = APIRouter(tags=["Sistema"])

VERSION_API = "1.0.0"


def _probar_conexion() -> None:
    conn = obtener_conexion()
    try:
        consultar_uno(conn, "SELECT 1 AS ok")
    finally:
        conn.close()


@router.get("/", summary="Información de la API")
def raiz() -> dict[str, str]:
    return {"mensaje": "API AYNI operativa. Documentación disponible en /docs", "version": VERSION_API}


@router.get("/api/health", summary="Estado de la API y de la base de datos")
def health() -> dict[str, Any]:
    try:
        _probar_conexion()
        return {"api": "ok", "base_datos": "ok"}
    except pyodbc.Error as exc:
        return {"api": "ok", "base_datos": "sin conexión", "detalle": traducir_error_sql(exc).detail}
    except Exception as exc:
        return {"api": "ok", "base_datos": "sin conexión", "detalle": str(exc)}


@router.get("/health/db", summary="Comprobación de salud de la base de datos SQL Server")
def health_db() -> dict[str, str]:
    if not settings.db_configurada:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="La conexión a SQL Server no está configurada (DB_SERVER, DB_NAME, DB_USER).",
        )
    try:
        _probar_conexion()
        return {"status": "ok"}
    except pyodbc.Error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No se pudo establecer conexión con SQL Server.",
        )
    except Exception as exc:
        logger.warning("Error en comprobación /health/db: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Servicio de base de datos no disponible.",
        )
