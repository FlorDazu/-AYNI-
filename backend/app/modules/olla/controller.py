"""HU-08: Panel de la dirigenta - estado diario y necesidades de su olla."""

import pyodbc
from fastapi import APIRouter, Depends

from app.config.database import get_db
from app.modules.olla import service
from app.modules.olla.schemas import EstadoDiario
from app.shared.security import get_id_olla_contexto

router = APIRouter(prefix="/api/olla", tags=["Panel dirigenta"])


@router.get("/mi-olla", summary="Datos de la olla vinculada al usuario")
def mi_olla(id_olla: int = Depends(get_id_olla_contexto), conn: pyodbc.Connection = Depends(get_db)):
    return service.obtener_mi_olla(conn, id_olla)


@router.put("/estado-diario", summary="Actualizar atención del día, frescos, beneficiarios y necesidades")
def actualizar_estado(
    datos: EstadoDiario,
    id_olla: int = Depends(get_id_olla_contexto),
    conn: pyodbc.Connection = Depends(get_db),
):
    return service.actualizar_estado_diario(conn, id_olla, datos)
