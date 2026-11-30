"""Consultas SQL de recetas: ingredientes con stock vigente y despacho atómico."""

from typing import Any

import pyodbc

from app.config.database import consultar, ejecutar_sp

SQL_RECETAS = """
SELECT r.id_receta, r.nombre, r.descripcion, r.raciones_base,
       ri.id_insumo, i.nombre AS insumo, i.unidad_base, ri.cantidad_base,
       ISNULL(s.stock_vigente, 0) AS stock_vigente
FROM dbo.recetas r
LEFT JOIN dbo.receta_ingredientes ri ON ri.id_receta = r.id_receta
LEFT JOIN dbo.insumos i ON i.id_insumo = ri.id_insumo
LEFT JOIN (
    SELECT id_insumo, SUM(cantidad_disponible) AS stock_vigente
    FROM dbo.lotes_inventario
    WHERE id_olla = ? AND estado = 'ACTIVO'
      AND (fecha_vencimiento IS NULL OR fecha_vencimiento >= CAST(GETDATE() AS DATE))
    GROUP BY id_insumo
) s ON s.id_insumo = ri.id_insumo
WHERE r.activa = 1
"""


def recetas_con_stock(conn: pyodbc.Connection, id_olla: int) -> list[dict[str, Any]]:
    return consultar(conn, SQL_RECETAS + " ORDER BY r.id_receta, i.nombre", id_olla)


def receta_con_stock(conn: pyodbc.Connection, id_olla: int, id_receta: int) -> list[dict[str, Any]]:
    return consultar(conn, SQL_RECETAS + " AND r.id_receta = ? ORDER BY i.nombre", id_olla, id_receta)


def despachar_receta(conn: pyodbc.Connection, id_olla: int, id_receta: int, id_usuario: int, raciones: int) -> dict[str, Any]:
    return ejecutar_sp(
        conn,
        "EXEC dbo.sp_DespacharRecetaAtomica @id_olla = ?, @id_receta = ?, @id_usuario = ?, @raciones = ?",
        id_olla,
        id_receta,
        id_usuario,
        raciones,
    )
