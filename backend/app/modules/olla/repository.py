"""Consultas SQL de la olla común (datos generales y estado diario)."""

from typing import Any

import pyodbc

from app.config.database import consultar_uno, ejecutar

SQL_OLLA_RESUMEN = """
SELECT o.id_olla, o.codigo_unico, o.nombre, o.direccion, o.referencia, o.telefono,
       o.beneficiarios, o.atiende_hoy, o.recibe_frescos, o.necesidades_urgentes,
       o.activada, o.verificada, o.fecha_registro,
       u.id_ubigeo, u.departamento, u.provincia, u.distrito
FROM dbo.ollas o
JOIN dbo.ubigeos u ON u.id_ubigeo = o.id_ubigeo
WHERE o.id_olla = ?
"""


def obtener_resumen(conn: pyodbc.Connection, id_olla: int) -> dict[str, Any] | None:
    return consultar_uno(conn, SQL_OLLA_RESUMEN, id_olla)


def actualizar_estado(conn: pyodbc.Connection, id_olla: int, cambios: dict[str, Any]) -> int:
    asignaciones = ", ".join(f"{campo} = ?" for campo in cambios)
    return ejecutar(conn, f"UPDATE dbo.ollas SET {asignaciones} WHERE id_olla = ?", *cambios.values(), id_olla)
