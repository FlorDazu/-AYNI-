"""Consultas SQL de donantes y donaciones (la donación en especie crea sus lotes en una transacción)."""

from typing import Any

import pyodbc

from app.config.database import consultar, consultar_uno, ejecutar_en_cursor, ejecutar_sp, transaccion
from app.modules.donaciones.schemas import DonacionCrear

SQL_DONANTE = """
SELECT d.id_donante, d.tipo_donante, d.nombre_razon_social, d.documento, d.telefono,
       d.direccion, d.es_frecuente, d.fecha_registro,
       (SELECT COUNT(*) FROM dbo.donaciones x WHERE x.id_donante = d.id_donante) AS total_donaciones
FROM dbo.donantes d
WHERE d.id_olla = ?
"""


# ---------------------------------------------------------------------------
# Donantes
# ---------------------------------------------------------------------------

def listar_donantes(
    conn: pyodbc.Connection, id_olla: int, tipo_donante: str | None, es_frecuente: bool | None, q: str | None
) -> list[dict[str, Any]]:
    sql, params = SQL_DONANTE, [id_olla]
    if tipo_donante:
        sql += " AND d.tipo_donante = ?"
        params.append(tipo_donante.strip().upper())
    if es_frecuente is not None:
        sql += " AND d.es_frecuente = ?"
        params.append(es_frecuente)
    if q:
        sql += " AND (d.nombre_razon_social LIKE ? OR d.documento LIKE ?)"
        params.extend([f"%{q.strip()}%"] * 2)
    sql += " ORDER BY d.es_frecuente DESC, d.nombre_razon_social"
    return consultar(conn, sql, *params)


def existe_documento(conn: pyodbc.Connection, id_olla: int, documento: str) -> bool:
    return bool(
        consultar_uno(conn, "SELECT 1 AS existe FROM dbo.donantes WHERE id_olla = ? AND documento = ?", id_olla, documento)
    )


def donante_pertenece_a_olla(conn: pyodbc.Connection, id_donante: int, id_olla: int) -> bool:
    return bool(
        consultar_uno(conn, "SELECT 1 AS existe FROM dbo.donantes WHERE id_donante = ? AND id_olla = ?", id_donante, id_olla)
    )


def crear_donante(
    conn: pyodbc.Connection,
    id_olla: int,
    tipo_donante: str,
    nombre_razon_social: str,
    documento: str | None,
    telefono: str | None,
    direccion: str | None,
    es_frecuente: bool,
) -> int:
    return ejecutar_sp(
        conn,
        """INSERT INTO dbo.donantes (id_olla, tipo_donante, nombre_razon_social, documento, telefono, direccion, es_frecuente)
           OUTPUT inserted.id_donante
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        id_olla,
        tipo_donante,
        nombre_razon_social,
        documento,
        telefono,
        direccion,
        es_frecuente,
    )["id_donante"]


def obtener_donante(conn: pyodbc.Connection, id_olla: int, id_donante: int) -> dict[str, Any] | None:
    return consultar_uno(conn, SQL_DONANTE + " AND d.id_donante = ?", id_olla, id_donante)


# ---------------------------------------------------------------------------
# Donaciones
# ---------------------------------------------------------------------------

def listar_donaciones(
    conn: pyodbc.Connection, id_olla: int, tipo_donacion: str | None, id_donante: int | None
) -> list[dict[str, Any]]:
    sql = """
        SELECT dn.id_donacion, dn.tipo_donacion, dn.monto_soles, dn.comprobante, dn.descripcion,
               dn.fecha_donacion, dn.id_donante, d.nombre_razon_social AS donante, d.tipo_donante
        FROM dbo.donaciones dn
        LEFT JOIN dbo.donantes d ON d.id_donante = dn.id_donante
        WHERE dn.id_olla = ?"""
    params: list = [id_olla]
    if tipo_donacion:
        sql += " AND dn.tipo_donacion = ?"
        params.append(tipo_donacion.strip().upper())
    if id_donante:
        sql += " AND dn.id_donante = ?"
        params.append(id_donante)
    sql += " ORDER BY dn.fecha_donacion DESC, dn.id_donacion DESC"
    return consultar(conn, sql, *params)


def lotes_de_donaciones(conn: pyodbc.Connection, id_olla: int) -> list[dict[str, Any]]:
    return consultar(
        conn,
        """SELECT l.id_donacion, l.id_lote, l.codigo_lote, l.id_insumo, i.nombre AS insumo, i.unidad_base,
                  l.cantidad_inicial, l.cantidad_disponible, l.fecha_vencimiento, l.estado
           FROM dbo.lotes_inventario l
           JOIN dbo.insumos i ON i.id_insumo = l.id_insumo
           WHERE l.id_olla = ? AND l.id_donacion IS NOT NULL
           ORDER BY l.id_lote""",
        id_olla,
    )


def insumos_por_id(conn: pyodbc.Connection, ids: list[int]) -> dict[int, dict[str, Any]]:
    marcadores = ", ".join("?" for _ in ids)
    return {
        fila["id_insumo"]: fila
        for fila in consultar(
            conn,
            f"SELECT id_insumo, nombre, requiere_vencimiento FROM dbo.insumos WHERE id_insumo IN ({marcadores})",
            *ids,
        )
    }


def registrar_donacion(
    conn: pyodbc.Connection, id_olla: int, id_usuario: int, datos: DonacionCrear
) -> tuple[int, list[dict[str, Any]]]:
    """Inserta la donación y, si es en especie, un lote por ítem (sp_RegistrarEntradaInventario).

    Todo ocurre en una sola transacción: si un ítem falla, no se guarda nada.
    """
    lotes_creados: list[dict[str, Any]] = []
    with transaccion(conn) as cursor:
        id_donacion = ejecutar_en_cursor(
            cursor,
            """INSERT INTO dbo.donaciones (id_olla, id_donante, tipo_donacion, monto_soles, comprobante, descripcion)
               OUTPUT inserted.id_donacion
               VALUES (?, ?, ?, ?, ?, ?)""",
            id_olla,
            datos.id_donante,
            datos.tipo_donacion,
            datos.monto_soles,
            datos.comprobante,
            datos.descripcion,
        )[0]["id_donacion"]

        if datos.tipo_donacion == "ESPECIE":
            for item in datos.items:
                filas = ejecutar_en_cursor(
                    cursor,
                    """EXEC dbo.sp_RegistrarEntradaInventario
                        @id_olla = ?, @id_insumo = ?, @id_usuario = ?, @id_donacion = ?,
                        @cantidad = ?, @fecha_vencimiento = ?, @motivo = ?""",
                    id_olla,
                    item.id_insumo,
                    id_usuario,
                    id_donacion,
                    item.cantidad,
                    item.fecha_vencimiento,
                    f"Ingreso por donación #{id_donacion}: {datos.descripcion}"[:250],
                )
                lote = filas[0] if filas else None
                if lote:
                    lote["id_insumo"] = item.id_insumo
                    lotes_creados.append(lote)
    return id_donacion, lotes_creados
