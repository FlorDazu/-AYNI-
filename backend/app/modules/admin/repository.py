"""Consultas SQL de administración: todas las ollas y todos los usuarios."""

from typing import Any

import pyodbc

from app.config.database import consultar, consultar_uno, ejecutar

SQL_OLLAS_ADMIN = """
SELECT o.id_olla, o.codigo_unico, o.nombre, o.direccion, o.referencia, o.telefono,
       o.beneficiarios, o.atiende_hoy, o.recibe_frescos, o.necesidades_urgentes,
       o.activada, o.verificada, o.fecha_registro,
       u.id_ubigeo, u.departamento, u.provincia, u.distrito,
       (SELECT COUNT(*) FROM dbo.usuarios x WHERE x.id_olla = o.id_olla) AS total_usuarios
FROM dbo.ollas o
JOIN dbo.ubigeos u ON u.id_ubigeo = o.id_ubigeo
WHERE 1 = 1
"""

SQL_USUARIOS_ADMIN = """
SELECT us.id_usuario, us.nombre_completo, us.username, us.telefono, us.rol, us.activo,
       us.intentos_fallidos, us.bloqueado_hasta,
       CAST(CASE WHEN us.bloqueado_hasta > SYSDATETIME() THEN 1 ELSE 0 END AS BIT) AS bloqueado,
       us.fecha_creacion, us.id_olla, o.codigo_unico AS codigo_olla, o.nombre AS nombre_olla,
       o.activada AS olla_activada
FROM dbo.usuarios us
LEFT JOIN dbo.ollas o ON o.id_olla = us.id_olla
WHERE 1 = 1
"""


def listar_ollas(conn: pyodbc.Connection, activada: bool | None, q: str | None) -> list[dict[str, Any]]:
    sql, params = SQL_OLLAS_ADMIN, []
    if activada is not None:
        sql += " AND o.activada = ?"
        params.append(activada)
    if q:
        sql += " AND (o.nombre LIKE ? OR o.codigo_unico LIKE ?)"
        params.extend([f"%{q.strip()}%"] * 2)
    return consultar(conn, sql + " ORDER BY o.id_olla", *params)


def obtener_olla(conn: pyodbc.Connection, id_olla: int) -> dict[str, Any] | None:
    return consultar_uno(conn, SQL_OLLAS_ADMIN + " AND o.id_olla = ?", id_olla)


def cambiar_estado_olla(conn: pyodbc.Connection, id_olla: int, activada: bool) -> int:
    return ejecutar(conn, "UPDATE dbo.ollas SET activada = ? WHERE id_olla = ?", activada, id_olla)


def listar_usuarios(
    conn: pyodbc.Connection, rol: str | None, activo: bool | None, q: str | None
) -> list[dict[str, Any]]:
    sql, params = SQL_USUARIOS_ADMIN, []
    if rol:
        sql += " AND us.rol = ?"
        params.append(rol.strip().upper())
    if activo is not None:
        sql += " AND us.activo = ?"
        params.append(activo)
    if q:
        sql += " AND (us.nombre_completo LIKE ? OR us.username LIKE ?)"
        params.extend([f"%{q.strip()}%"] * 2)
    return consultar(conn, sql + " ORDER BY us.id_usuario", *params)


def existe_usuario(conn: pyodbc.Connection, id_usuario: int) -> bool:
    return consultar_uno(conn, "SELECT id_usuario FROM dbo.usuarios WHERE id_usuario = ?", id_usuario) is not None


def obtener_usuario(conn: pyodbc.Connection, id_usuario: int) -> dict[str, Any] | None:
    return consultar_uno(conn, SQL_USUARIOS_ADMIN + " AND us.id_usuario = ?", id_usuario)


def actualizar_usuario(conn: pyodbc.Connection, id_usuario: int, asignaciones: list[str], params: list) -> int:
    return ejecutar(conn, f"UPDATE dbo.usuarios SET {', '.join(asignaciones)} WHERE id_usuario = ?", *params, id_usuario)
