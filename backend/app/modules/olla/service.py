"""Reglas de negocio del panel de la dirigenta (HU-08)."""

from typing import Any

import pyodbc
from fastapi import HTTPException, status

from app.modules.olla import repository
from app.modules.olla.schemas import EstadoDiario


def obtener_mi_olla(conn: pyodbc.Connection, id_olla: int) -> dict[str, Any]:
    olla = repository.obtener_resumen(conn, id_olla)
    if olla is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No se encontró la olla común.")
    return olla


def actualizar_estado_diario(conn: pyodbc.Connection, id_olla: int, datos: EstadoDiario) -> dict[str, Any]:
    cambios = datos.model_dump(include=datos.model_fields_set)
    if "necesidades_urgentes" in cambios:
        cambios["necesidades_urgentes"] = (cambios["necesidades_urgentes"] or "").strip() or None
    for campo in ("atiende_hoy", "recibe_frescos", "beneficiarios"):
        if campo in cambios and cambios[campo] is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"El campo «{campo.replace('_', ' ')}» no puede quedar vacío.",
            )

    repository.actualizar_estado(conn, id_olla, cambios)
    return {
        "mensaje": "El estado diario de su olla fue actualizado y ya se muestra en el portal público.",
        "olla": repository.obtener_resumen(conn, id_olla),
    }
