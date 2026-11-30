"""Reglas de negocio del portal público (HU-01 a HU-04)."""

from typing import Any

import pyodbc
from fastapi import HTTPException, status

from app.modules.public import repository
from app.modules.public.schemas import OllaRegistro


def obtener_olla(conn: pyodbc.Connection, id_olla: int) -> dict[str, Any]:
    olla = repository.obtener_olla(conn, id_olla)
    if olla is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="La olla común no existe o no se encuentra activa.",
        )
    return olla


def registrar_olla(conn: pyodbc.Connection, datos: OllaRegistro) -> dict[str, Any]:
    creada = repository.registrar_olla(
        conn,
        datos.nombre,
        datos.id_ubigeo,
        datos.direccion,
        datos.telefono,
        datos.referencia,
        datos.beneficiarios,
    )
    olla = repository.obtener_olla(conn, creada["id_olla"])
    return {
        "mensaje": f"La olla común fue registrada con el código {creada['codigo_unico']} y ya es visible en el portal.",
        "olla": olla,
    }
