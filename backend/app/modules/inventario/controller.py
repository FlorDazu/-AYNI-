"""HU-11: Inventario PEPS - catálogo, stock consolidado, lotes con semáforo, entradas, salidas y descartes."""

from typing import Literal

import pyodbc
from fastapi import APIRouter, Depends, Query, status

from app.config.database import get_db
from app.modules.inventario import repository, service
from app.modules.inventario.schemas import DescarteLote, EntradaInventario, SalidaInventario
from app.shared.security import get_id_olla_contexto, get_usuario_actual

router = APIRouter(prefix="/api", tags=["Inventario PEPS"])


@router.get("/insumos", summary="Catálogo de insumos")
def listar_insumos(
    categoria: str | None = Query(default=None, max_length=60),
    conn: pyodbc.Connection = Depends(get_db),
    _: dict = Depends(get_usuario_actual),
):
    return repository.listar_insumos(conn, categoria)


@router.get("/inventario/stock", summary="Stock vigente consolidado por insumo con alerta de stock bajo")
def stock(
    solo_alertas: bool = Query(default=False, description="true = solo insumos con stock bajo"),
    id_olla: int = Depends(get_id_olla_contexto),
    conn: pyodbc.Connection = Depends(get_db),
):
    return service.stock(conn, id_olla, solo_alertas)


@router.get("/inventario/lotes", summary="Lotes de la olla con días para vencer y semáforo")
def lotes(
    estado: Literal["ACTIVO", "AGOTADO", "DESCARTADO", "TODOS"] = Query(default="ACTIVO"),
    semaforo: Literal["VIGENTE", "POR_VENCER", "VENCIDO"] | None = Query(default=None),
    id_insumo: int | None = Query(default=None, gt=0),
    id_olla: int = Depends(get_id_olla_contexto),
    conn: pyodbc.Connection = Depends(get_db),
):
    return repository.listar_lotes(conn, id_olla, estado, semaforo, id_insumo)


@router.post("/inventario/entrada", status_code=status.HTTP_201_CREATED, summary="Registrar entrada manual (crea lote)")
def entrada(
    datos: EntradaInventario,
    usuario: dict = Depends(get_usuario_actual),
    id_olla: int = Depends(get_id_olla_contexto),
    conn: pyodbc.Connection = Depends(get_db),
):
    return service.registrar_entrada(conn, id_olla, usuario, datos)


@router.post("/inventario/salida", summary="Registrar salida por método PEPS")
def salida(
    datos: SalidaInventario,
    usuario: dict = Depends(get_usuario_actual),
    id_olla: int = Depends(get_id_olla_contexto),
    conn: pyodbc.Connection = Depends(get_db),
):
    return service.registrar_salida(conn, id_olla, usuario, datos)


@router.post("/inventario/descartar", summary="Descartar lote dañado o vencido (motivo obligatorio)")
def descartar(
    datos: DescarteLote,
    usuario: dict = Depends(get_usuario_actual),
    id_olla: int = Depends(get_id_olla_contexto),
    conn: pyodbc.Connection = Depends(get_db),
):
    return service.descartar_lote(conn, id_olla, usuario, datos)
