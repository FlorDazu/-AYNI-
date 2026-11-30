"""HU-09 / HU-10: Donantes (registro manual) y donaciones monetarias o en especie."""

import pyodbc
from fastapi import APIRouter, Depends, Query, status

from app.config.database import get_db
from app.modules.donaciones import repository, service
from app.modules.donaciones.schemas import DonacionCrear, DonanteCrear
from app.shared.security import get_id_olla_contexto, get_usuario_actual

router = APIRouter(prefix="/api", tags=["Donantes y donaciones"])


@router.get("/donantes", summary="Directorio de donantes de la olla")
def listar_donantes(
    tipo_donante: str | None = Query(default=None, description="PERSONA_NATURAL, EMPRESA, MERCADO o INSTITUCION"),
    es_frecuente: bool | None = None,
    q: str | None = Query(default=None, max_length=100, description="Buscar por nombre o documento"),
    id_olla: int = Depends(get_id_olla_contexto),
    conn: pyodbc.Connection = Depends(get_db),
):
    return repository.listar_donantes(conn, id_olla, tipo_donante, es_frecuente, q)


@router.post("/donantes", status_code=status.HTTP_201_CREATED, summary="Registrar donante manualmente")
def crear_donante(
    datos: DonanteCrear,
    id_olla: int = Depends(get_id_olla_contexto),
    conn: pyodbc.Connection = Depends(get_db),
):
    return service.crear_donante(conn, id_olla, datos)


@router.get("/donaciones", summary="Donaciones recibidas por la olla")
def listar_donaciones(
    tipo_donacion: str | None = Query(default=None, description="ESPECIE o MONETARIA"),
    id_donante: int | None = Query(default=None, gt=0),
    id_olla: int = Depends(get_id_olla_contexto),
    conn: pyodbc.Connection = Depends(get_db),
):
    return service.listar_donaciones(conn, id_olla, tipo_donacion, id_donante)


@router.post("/donaciones", status_code=status.HTTP_201_CREATED, summary="Registrar donación monetaria o en especie")
def crear_donacion(
    datos: DonacionCrear,
    usuario: dict = Depends(get_usuario_actual),
    id_olla: int = Depends(get_id_olla_contexto),
    conn: pyodbc.Connection = Depends(get_db),
):
    return service.crear_donacion(conn, id_olla, usuario, datos)
