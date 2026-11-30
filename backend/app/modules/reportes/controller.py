"""HU-14: Kardex correlativo, reporte consolidado y exportación CSV."""

from datetime import date
from typing import Literal

import pyodbc
from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse

from app.config.database import get_db
from app.modules.reportes import service
from app.shared.security import get_id_olla_contexto

router = APIRouter(prefix="/api", tags=["Kardex y reportes"])


@router.get("/movimientos", summary="Kardex correlativo de movimientos (#E-, #S-, #D-)")
def movimientos(
    tipo: Literal["ENTRADA", "SALIDA", "DESCARTE"] | None = Query(default=None),
    id_insumo: int | None = Query(default=None, gt=0),
    fecha_desde: date | None = Query(default=None, description="AAAA-MM-DD"),
    fecha_hasta: date | None = Query(default=None, description="AAAA-MM-DD"),
    limite: int = Query(default=500, ge=1, le=5000),
    id_olla: int = Depends(get_id_olla_contexto),
    conn: pyodbc.Connection = Depends(get_db),
):
    return service.kardex(conn, id_olla, tipo, id_insumo, fecha_desde, fecha_hasta, limite)


@router.get("/reportes/resumen", summary="Reporte consolidado de la olla (JSON)")
def resumen(
    fecha_desde: date | None = Query(default=None, description="AAAA-MM-DD"),
    fecha_hasta: date | None = Query(default=None, description="AAAA-MM-DD"),
    id_olla: int = Depends(get_id_olla_contexto),
    conn: pyodbc.Connection = Depends(get_db),
):
    return service.resumen(conn, id_olla, fecha_desde, fecha_hasta)


@router.get("/reportes/exportar-csv", summary="Descargar reporte en CSV (kardex, stock o donaciones)")
def exportar_csv(
    tipo: Literal["movimientos", "stock", "donaciones"] = Query(default="movimientos"),
    fecha_desde: date | None = Query(default=None, description="AAAA-MM-DD"),
    fecha_hasta: date | None = Query(default=None, description="AAAA-MM-DD"),
    id_olla: int = Depends(get_id_olla_contexto),
    conn: pyodbc.Connection = Depends(get_db),
):
    nombre, contenido = service.generar_csv(conn, id_olla, tipo, fecha_desde, fecha_hasta)
    return StreamingResponse(
        iter([contenido]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{nombre}"'},
    )
