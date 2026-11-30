"""Consultas SQL del kardex y de los reportes (la olla de cada movimiento se toma de su lote)."""

from datetime import date, datetime, timedelta
from typing import Any

import pyodbc

from app.config.database import consultar, consultar_uno

SQL_MOVIMIENTOS = """
SELECT m.id_movimiento, m.codigo_correlativo, m.tipo_movimiento, m.fecha_movimiento,
       l.id_insumo, i.nombre AS insumo, i.unidad_base,
       m.id_lote, l.codigo_lote, m.cantidad, m.saldo_anterior, m.saldo_posterior, m.motivo,
       m.id_usuario, u.nombre_completo AS usuario
FROM dbo.movimientos_inventario m
JOIN dbo.lotes_inventario l ON l.id_lote = m.id_lote
JOIN dbo.insumos i ON i.id_insumo = l.id_insumo
LEFT JOIN dbo.usuarios u ON u.id_usuario = m.id_usuario
WHERE l.id_olla = ?
"""


def _filtrar_movimientos(
    id_olla: int,
    tipo: str | None,
    id_insumo: int | None,
    fecha_desde: date | None,
    fecha_hasta: date | None,
) -> tuple[str, list]:
    sql, params = SQL_MOVIMIENTOS, [id_olla]
    if tipo:
        sql += " AND m.tipo_movimiento = ?"
        params.append(tipo)
    if id_insumo:
        sql += " AND l.id_insumo = ?"
        params.append(id_insumo)
    if fecha_desde:
        sql += " AND m.fecha_movimiento >= ?"
        params.append(datetime.combine(fecha_desde, datetime.min.time()))
    if fecha_hasta:
        sql += " AND m.fecha_movimiento < ?"
        params.append(datetime.combine(fecha_hasta + timedelta(days=1), datetime.min.time()))
    return sql, params


def listar_movimientos(
    conn: pyodbc.Connection,
    id_olla: int,
    tipo: str | None,
    id_insumo: int | None,
    fecha_desde: date | None,
    fecha_hasta: date | None,
    limite: int | None = None,
    recientes_primero: bool = True,
) -> list[dict[str, Any]]:
    sql, params = _filtrar_movimientos(id_olla, tipo, id_insumo, fecha_desde, fecha_hasta)
    if limite:
        sql = sql.replace("SELECT m.id_movimiento", f"SELECT TOP ({int(limite)}) m.id_movimiento", 1)
    orden = " ORDER BY m.fecha_movimiento DESC, m.id_movimiento DESC" if recientes_primero else " ORDER BY m.id_movimiento"
    return consultar(conn, sql + orden, *params)


def datos_olla(conn: pyodbc.Connection, id_olla: int) -> dict[str, Any] | None:
    return consultar_uno(
        conn,
        """SELECT o.id_olla, o.codigo_unico, o.nombre, o.beneficiarios, o.atiende_hoy, o.activada,
                  u.departamento, u.provincia, u.distrito
           FROM dbo.ollas o JOIN dbo.ubigeos u ON u.id_ubigeo = o.id_ubigeo WHERE o.id_olla = ?""",
        id_olla,
    )


def resumen_donaciones(conn: pyodbc.Connection, id_olla: int, desde: datetime, hasta: datetime) -> dict[str, Any] | None:
    return consultar_uno(
        conn,
        """SELECT COUNT(*) AS total,
                  SUM(CASE WHEN tipo_donacion = 'ESPECIE' THEN 1 ELSE 0 END) AS en_especie,
                  SUM(CASE WHEN tipo_donacion = 'MONETARIA' THEN 1 ELSE 0 END) AS monetarias,
                  ISNULL(SUM(monto_soles), 0) AS monto_total_soles,
                  COUNT(DISTINCT id_donante) AS donantes_distintos
           FROM dbo.donaciones WHERE id_olla = ? AND fecha_donacion >= ? AND fecha_donacion < ?""",
        id_olla, desde, hasta,
    )


def movimientos_por_tipo(conn: pyodbc.Connection, id_olla: int, desde: datetime, hasta: datetime) -> list[dict[str, Any]]:
    return consultar(
        conn,
        """SELECT m.tipo_movimiento, COUNT(*) AS cantidad_movimientos, SUM(m.cantidad) AS cantidad_total
           FROM dbo.movimientos_inventario m
           JOIN dbo.lotes_inventario l ON l.id_lote = m.id_lote
           WHERE l.id_olla = ? AND m.fecha_movimiento >= ? AND m.fecha_movimiento < ?
           GROUP BY m.tipo_movimiento""",
        id_olla, desde, hasta,
    )


def resumen_despachos(conn: pyodbc.Connection, id_olla: int, desde: datetime, hasta: datetime) -> dict[str, Any] | None:
    return consultar_uno(
        conn,
        """SELECT COUNT(*) AS total_despachos, ISNULL(SUM(raciones_servidas), 0) AS raciones_servidas
           FROM dbo.despachos_receta WHERE id_olla = ? AND fecha_despacho >= ? AND fecha_despacho < ?""",
        id_olla, desde, hasta,
    )


def lotes_por_semaforo(conn: pyodbc.Connection, id_olla: int) -> list[dict[str, Any]]:
    return consultar(
        conn,
        """SELECT semaforo, COUNT(*) AS lotes FROM (
               SELECT CASE
                   WHEN fecha_vencimiento IS NULL THEN 'VIGENTE'
                   WHEN fecha_vencimiento < CAST(GETDATE() AS DATE) THEN 'VENCIDO'
                   WHEN DATEDIFF(DAY, CAST(GETDATE() AS DATE), fecha_vencimiento) <= 7 THEN 'POR_VENCER'
                   ELSE 'VIGENTE' END AS semaforo
               FROM dbo.lotes_inventario
               WHERE id_olla = ? AND estado = 'ACTIVO' AND cantidad_disponible > 0
           ) t GROUP BY semaforo""",
        id_olla,
    )


def donaciones_para_csv(
    conn: pyodbc.Connection, id_olla: int, fecha_desde: date | None, fecha_hasta: date | None
) -> list[dict[str, Any]]:
    sql = """SELECT dn.id_donacion, dn.fecha_donacion, dn.tipo_donacion, d.nombre_razon_social AS donante,
                    dn.monto_soles, dn.comprobante, dn.descripcion
             FROM dbo.donaciones dn LEFT JOIN dbo.donantes d ON d.id_donante = dn.id_donante
             WHERE dn.id_olla = ?"""
    params: list = [id_olla]
    if fecha_desde:
        sql += " AND dn.fecha_donacion >= ?"
        params.append(datetime.combine(fecha_desde, datetime.min.time()))
    if fecha_hasta:
        sql += " AND dn.fecha_donacion < ?"
        params.append(datetime.combine(fecha_hasta + timedelta(days=1), datetime.min.time()))
    return consultar(conn, sql + " ORDER BY dn.fecha_donacion", *params)
