"""Consultas SQL del inventario: catálogo, stock, lotes con semáforo y procedimientos PEPS."""

from datetime import date
from decimal import Decimal
from typing import Any

import pyodbc

from app.config.database import consultar, consultar_uno, ejecutar_sp

DIAS_POR_VENCER = 7

SQL_STOCK = """
SELECT i.id_insumo, i.nombre, i.categoria, i.unidad_base, i.requiere_vencimiento, i.stock_minimo,
       ISNULL(SUM(CASE WHEN l.fecha_vencimiento IS NULL OR l.fecha_vencimiento >= CAST(GETDATE() AS DATE)
                       THEN l.cantidad_disponible END), 0) AS stock_actual,
       ISNULL(SUM(CASE WHEN l.fecha_vencimiento < CAST(GETDATE() AS DATE)
                       THEN l.cantidad_disponible END), 0) AS stock_vencido,
       COUNT(l.id_lote) AS lotes_activos,
       MIN(CASE WHEN l.fecha_vencimiento >= CAST(GETDATE() AS DATE) THEN l.fecha_vencimiento END) AS proximo_vencimiento
FROM dbo.insumos i
LEFT JOIN dbo.lotes_inventario l
       ON l.id_insumo = i.id_insumo AND l.id_olla = ? AND l.estado = 'ACTIVO' AND l.cantidad_disponible > 0
GROUP BY i.id_insumo, i.nombre, i.categoria, i.unidad_base, i.requiere_vencimiento, i.stock_minimo
ORDER BY i.categoria, i.nombre
"""

SQL_LOTES = f"""
SELECT * FROM (
    SELECT l.id_lote, l.codigo_lote, l.id_insumo, i.nombre AS insumo, i.categoria, i.unidad_base,
           l.id_donacion, l.cantidad_inicial, l.cantidad_disponible, l.fecha_ingreso, l.fecha_vencimiento, l.estado,
           DATEDIFF(DAY, CAST(GETDATE() AS DATE), l.fecha_vencimiento) AS dias_para_vencer,
           CASE
               WHEN l.fecha_vencimiento IS NULL THEN 'VIGENTE'
               WHEN l.fecha_vencimiento < CAST(GETDATE() AS DATE) THEN 'VENCIDO'
               WHEN DATEDIFF(DAY, CAST(GETDATE() AS DATE), l.fecha_vencimiento) <= {DIAS_POR_VENCER} THEN 'POR_VENCER'
               ELSE 'VIGENTE'
           END AS semaforo
    FROM dbo.lotes_inventario l
    JOIN dbo.insumos i ON i.id_insumo = l.id_insumo
    WHERE l.id_olla = ?
) t
WHERE 1 = 1
"""


def listar_insumos(conn: pyodbc.Connection, categoria: str | None) -> list[dict[str, Any]]:
    sql = "SELECT id_insumo, nombre, categoria, unidad_base, requiere_vencimiento, stock_minimo FROM dbo.insumos"
    params: list = []
    if categoria:
        sql += " WHERE categoria = ?"
        params.append(categoria.strip())
    return consultar(conn, sql + " ORDER BY categoria, nombre", *params)


def obtener_insumo(conn: pyodbc.Connection, id_insumo: int) -> dict[str, Any] | None:
    return consultar_uno(
        conn, "SELECT nombre, unidad_base, requiere_vencimiento FROM dbo.insumos WHERE id_insumo = ?", id_insumo
    )


def stock_por_olla(conn: pyodbc.Connection, id_olla: int) -> list[dict[str, Any]]:
    return consultar(conn, SQL_STOCK, id_olla)


def listar_lotes(
    conn: pyodbc.Connection, id_olla: int, estado: str, semaforo: str | None, id_insumo: int | None
) -> list[dict[str, Any]]:
    sql, params = SQL_LOTES, [id_olla]
    if estado != "TODOS":
        sql += " AND estado = ?"
        params.append(estado)
    if semaforo:
        sql += " AND semaforo = ?"
        params.append(semaforo)
    if id_insumo:
        sql += " AND id_insumo = ?"
        params.append(id_insumo)
    # Orden PEPS: primero en vencer, luego primero en entrar
    sql += " ORDER BY CASE WHEN fecha_vencimiento IS NULL THEN 1 ELSE 0 END, fecha_vencimiento, fecha_ingreso, id_lote"
    return consultar(conn, sql, *params)


def obtener_lote_de_olla(conn: pyodbc.Connection, id_lote: int, id_olla: int) -> dict[str, Any] | None:
    return consultar_uno(
        conn,
        """SELECT i.nombre, i.unidad_base FROM dbo.lotes_inventario l
           JOIN dbo.insumos i ON i.id_insumo = l.id_insumo WHERE l.id_lote = ? AND l.id_olla = ?""",
        id_lote,
        id_olla,
    )


def registrar_entrada(
    conn: pyodbc.Connection,
    id_olla: int,
    id_insumo: int,
    id_usuario: int,
    cantidad: Decimal,
    fecha_vencimiento: date | None,
    motivo: str,
) -> dict[str, Any]:
    return ejecutar_sp(
        conn,
        """EXEC dbo.sp_RegistrarEntradaInventario
            @id_olla = ?, @id_insumo = ?, @id_usuario = ?, @id_donacion = NULL,
            @cantidad = ?, @fecha_vencimiento = ?, @motivo = ?""",
        id_olla,
        id_insumo,
        id_usuario,
        cantidad,
        fecha_vencimiento,
        motivo,
    )


def ultimo_movimiento(conn: pyodbc.Connection) -> int:
    return consultar_uno(conn, "SELECT ISNULL(MAX(id_movimiento), 0) AS ultimo FROM dbo.movimientos_inventario")["ultimo"]


def registrar_salida_peps(
    conn: pyodbc.Connection, id_olla: int, id_insumo: int, id_usuario: int, cantidad: Decimal, motivo: str
) -> dict[str, Any]:
    return ejecutar_sp(
        conn,
        """EXEC dbo.sp_RegistrarSalidaPEPS
            @id_olla = ?, @id_insumo = ?, @id_usuario = ?, @cantidad = ?, @motivo = ?, @silencioso = 0""",
        id_olla,
        id_insumo,
        id_usuario,
        cantidad,
        motivo,
    )


def salidas_desde(
    conn: pyodbc.Connection, desde_id: int, id_olla: int, id_insumo: int, id_usuario: int
) -> list[dict[str, Any]]:
    """Movimientos #S- creados por una salida PEPS (la olla y el insumo se toman del lote)."""
    return consultar(
        conn,
        """SELECT m.codigo_correlativo, l.codigo_lote, m.cantidad, m.saldo_posterior
           FROM dbo.movimientos_inventario m
           JOIN dbo.lotes_inventario l ON l.id_lote = m.id_lote
           WHERE m.id_movimiento > ? AND l.id_olla = ? AND l.id_insumo = ? AND m.id_usuario = ?
             AND m.tipo_movimiento = 'SALIDA'
           ORDER BY m.id_movimiento""",
        desde_id,
        id_olla,
        id_insumo,
        id_usuario,
    )


def descartar_lote(conn: pyodbc.Connection, id_olla: int, id_lote: int, id_usuario: int, motivo: str) -> dict[str, Any]:
    return ejecutar_sp(
        conn,
        "EXEC dbo.sp_DescartarLote @id_olla = ?, @id_lote = ?, @id_usuario = ?, @motivo = ?",
        id_olla,
        id_lote,
        id_usuario,
        motivo,
    )
