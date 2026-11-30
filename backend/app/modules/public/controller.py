"""HU-01 a HU-04: Portal público (KPIs, búsqueda geográfica, ficha y registro directo)."""

import pyodbc
from fastapi import APIRouter, Depends, Query, status

from app.config.database import get_db
from app.modules.public import repository, service
from app.modules.public.schemas import OllaRegistro

router = APIRouter(prefix="/api/public", tags=["Portal público"])


@router.get("/kpis", summary="Indicadores de impacto en tiempo real")
def kpis(conn: pyodbc.Connection = Depends(get_db)):
    return repository.kpis(conn)


@router.get("/ubigeos", summary="Catálogo geográfico (departamento, provincia, distrito)")
def ubigeos(
    departamento: str | None = Query(default=None, max_length=80),
    provincia: str | None = Query(default=None, max_length=80),
    conn: pyodbc.Connection = Depends(get_db),
):
    return repository.listar_ubigeos(conn, departamento, provincia)


@router.get("/ollas", summary="Ollas comunes activas con filtros geográficos")
def listar_ollas(
    departamento: str | None = Query(default=None, max_length=80),
    provincia: str | None = Query(default=None, max_length=80),
    distrito: str | None = Query(default=None, max_length=80),
    id_ubigeo: int | None = Query(default=None, gt=0),
    atiende_hoy: bool | None = Query(default=None),
    recibe_frescos: bool | None = Query(default=None),
    q: str | None = Query(default=None, max_length=100, description="Buscar por nombre o código"),
    conn: pyodbc.Connection = Depends(get_db),
):
    filtros = {
        "u.departamento": departamento,
        "u.provincia": provincia,
        "u.distrito": distrito,
        "u.id_ubigeo": id_ubigeo,
        "o.atiende_hoy": atiende_hoy,
        "o.recibe_frescos": recibe_frescos,
    }
    return repository.listar_ollas(conn, filtros, q)


@router.get("/ollas/{id_olla}", summary="Ficha pública detallada de una olla")
def detalle_olla(id_olla: int, conn: pyodbc.Connection = Depends(get_db)):
    return service.obtener_olla(conn, id_olla)


@router.post("/ollas", status_code=status.HTTP_201_CREATED, summary="Registro directo de nueva olla común")
def registrar_olla(datos: OllaRegistro, conn: pyodbc.Connection = Depends(get_db)):
    return service.registrar_olla(conn, datos)
