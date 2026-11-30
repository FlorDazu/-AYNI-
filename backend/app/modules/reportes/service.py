"""Reglas de negocio del kardex, el reporte consolidado y la exportación CSV (HU-14)."""

import csv
import io
from datetime import date, datetime, timedelta
from typing import Any

import pyodbc
from fastapi import HTTPException, status

from app.modules.inventario.repository import stock_por_olla
from app.modules.reportes import repository


def validar_rango(fecha_desde: date | None, fecha_hasta: date | None) -> None:
    if fecha_desde and fecha_hasta and fecha_desde > fecha_hasta:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La fecha inicial no puede ser posterior a la fecha final.",
        )


def kardex(
    conn: pyodbc.Connection,
    id_olla: int,
    tipo: str | None,
    id_insumo: int | None,
    fecha_desde: date | None,
    fecha_hasta: date | None,
    limite: int,
) -> list[dict[str, Any]]:
    validar_rango(fecha_desde, fecha_hasta)
    return repository.listar_movimientos(conn, id_olla, tipo, id_insumo, fecha_desde, fecha_hasta, limite=limite)


def resumen(conn: pyodbc.Connection, id_olla: int, fecha_desde: date | None, fecha_hasta: date | None) -> dict[str, Any]:
    validar_rango(fecha_desde, fecha_hasta)
    desde = datetime.combine(fecha_desde, datetime.min.time()) if fecha_desde else datetime(1900, 1, 1)
    hasta = datetime.combine((fecha_hasta or date(9998, 12, 30)) + timedelta(days=1), datetime.min.time())

    stock = stock_por_olla(conn, id_olla)
    stock_bajo = [
        {"id_insumo": s["id_insumo"], "insumo": s["nombre"], "stock_actual": s["stock_actual"],
         "stock_minimo": s["stock_minimo"], "unidad_base": s["unidad_base"]}
        for s in stock if s["stock_actual"] < s["stock_minimo"]
    ]

    movimientos_por_tipo = {t: {"cantidad_movimientos": 0, "cantidad_total": 0} for t in ("ENTRADA", "SALIDA", "DESCARTE")}
    for m in repository.movimientos_por_tipo(conn, id_olla, desde, hasta):
        movimientos_por_tipo[m["tipo_movimiento"]] = {
            "cantidad_movimientos": m["cantidad_movimientos"], "cantidad_total": m["cantidad_total"]
        }
    lotes_semaforo = {"VIGENTE": 0, "POR_VENCER": 0, "VENCIDO": 0}
    for s in repository.lotes_por_semaforo(conn, id_olla):
        lotes_semaforo[s["semaforo"]] = s["lotes"]

    return {
        "generado_en": datetime.now(),
        "periodo": {"desde": fecha_desde, "hasta": fecha_hasta},
        "olla": repository.datos_olla(conn, id_olla),
        "donaciones": repository.resumen_donaciones(conn, id_olla, desde, hasta),
        "movimientos_por_tipo": movimientos_por_tipo,
        "despachos": repository.resumen_despachos(conn, id_olla, desde, hasta),
        "lotes_activos_por_semaforo": lotes_semaforo,
        "insumos_stock_bajo": stock_bajo,
        "stock": stock,
    }


def generar_csv(
    conn: pyodbc.Connection, id_olla: int, tipo: str, fecha_desde: date | None, fecha_hasta: date | None
) -> tuple[str, str]:
    """Devuelve (nombre_de_archivo, contenido_csv) separado por ';' y con BOM para Excel."""
    if tipo == "movimientos":
        validar_rango(fecha_desde, fecha_hasta)
        filas = repository.listar_movimientos(conn, id_olla, None, None, fecha_desde, fecha_hasta, recientes_primero=False)
        columnas = ["codigo_correlativo", "fecha_movimiento", "tipo_movimiento", "insumo", "unidad_base",
                    "codigo_lote", "cantidad", "saldo_anterior", "saldo_posterior", "motivo", "usuario"]
    elif tipo == "stock":
        filas = stock_por_olla(conn, id_olla)
        for f in filas:
            f["alerta_stock_bajo"] = "SI" if f["stock_actual"] < f["stock_minimo"] else "NO"
        columnas = ["nombre", "categoria", "unidad_base", "stock_actual", "stock_minimo", "alerta_stock_bajo",
                    "stock_vencido", "lotes_activos", "proximo_vencimiento"]
    else:
        validar_rango(fecha_desde, fecha_hasta)
        filas = repository.donaciones_para_csv(conn, id_olla, fecha_desde, fecha_hasta)
        columnas = ["id_donacion", "fecha_donacion", "tipo_donacion", "donante", "monto_soles", "comprobante", "descripcion"]

    buffer = io.StringIO()
    buffer.write("﻿")  # BOM para que Excel reconozca tildes y ñ
    escritor = csv.DictWriter(buffer, fieldnames=columnas, extrasaction="ignore", delimiter=";")
    escritor.writeheader()
    for fila in filas:
        escritor.writerow({c: ("" if fila.get(c) is None else fila.get(c)) for c in columnas})

    nombre = f"ayni_{tipo}_olla{id_olla}_{date.today():%Y%m%d}.csv"
    return nombre, buffer.getvalue()
