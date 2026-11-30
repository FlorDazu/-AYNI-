"""Consultas SQL del portal público: KPIs, ubigeos, ollas activas y registro directo."""

from typing import Any

import pyodbc

from app.config.database import consultar, consultar_uno, ejecutar_sp

SQL_OLLA_PUBLICA = """
SELECT o.id_olla, o.codigo_unico, o.nombre, o.direccion, o.referencia, o.telefono,
       o.beneficiarios, o.atiende_hoy, o.recibe_frescos, o.necesidades_urgentes,
       o.verificada, o.fecha_registro,
       u.id_ubigeo, u.departamento, u.provincia, u.distrito
FROM dbo.ollas o
JOIN dbo.ubigeos u ON u.id_ubigeo = o.id_ubigeo
WHERE o.activada = 1
"""


def kpis(conn: pyodbc.Connection) -> dict[str, Any] | None:
    return consultar_uno(
        conn,
        """SELECT
            (SELECT COUNT(*) FROM dbo.ollas WHERE activada = 1) AS ollas_activas,
            (SELECT COUNT(*) FROM dbo.ollas WHERE activada = 1 AND atiende_hoy = 1) AS ollas_atienden_hoy,
            (SELECT ISNULL(SUM(beneficiarios), 0) FROM dbo.ollas WHERE activada = 1 AND atiende_hoy = 1) AS beneficiarios_hoy,
            (SELECT ISNULL(SUM(beneficiarios), 0) FROM dbo.ollas WHERE activada = 1) AS beneficiarios_totales,
            (SELECT COUNT(DISTINCT id_ubigeo) FROM dbo.ollas WHERE activada = 1) AS distritos_cubiertos,
            (SELECT COUNT(*) FROM dbo.donaciones) AS total_donaciones,
            (SELECT ISNULL(SUM(monto_soles), 0) FROM dbo.donaciones WHERE tipo_donacion = 'MONETARIA') AS monto_donado_soles,
            (SELECT COUNT(*) FROM dbo.movimientos_inventario) AS total_movimientos""",
    )


def listar_ubigeos(conn: pyodbc.Connection, departamento: str | None, provincia: str | None) -> list[dict[str, Any]]:
    sql = "SELECT id_ubigeo, departamento, provincia, distrito FROM dbo.ubigeos WHERE 1 = 1"
    params: list = []
    if departamento:
        sql += " AND departamento = ?"
        params.append(departamento.strip())
    if provincia:
        sql += " AND provincia = ?"
        params.append(provincia.strip())
    sql += " ORDER BY departamento, provincia, distrito"
    return consultar(conn, sql, *params)


def listar_ollas(conn: pyodbc.Connection, filtros: dict[str, Any], q: str | None) -> list[dict[str, Any]]:
    sql = SQL_OLLA_PUBLICA
    params: list = []
    for columna, valor in filtros.items():
        if valor is None or valor == "":
            continue
        sql += f" AND {columna} = ?"
        params.append(valor.strip() if isinstance(valor, str) else valor)
    if q:
        sql += " AND (o.nombre LIKE ? OR o.codigo_unico LIKE ?)"
        patron = f"%{q.strip()}%"
        params.extend([patron, patron])
    sql += " ORDER BY o.atiende_hoy DESC, o.nombre"
    return consultar(conn, sql, *params)


def obtener_olla(conn: pyodbc.Connection, id_olla: int) -> dict[str, Any] | None:
    return consultar_uno(conn, SQL_OLLA_PUBLICA + " AND o.id_olla = ?", id_olla)


def registrar_olla(
    conn: pyodbc.Connection,
    nombre: str,
    id_ubigeo: int,
    direccion: str,
    telefono: str,
    referencia: str | None,
    beneficiarios: int,
) -> dict[str, Any]:
    return ejecutar_sp(
        conn,
        """EXEC dbo.sp_RegistrarOlla @nombre = ?, @id_ubigeo = ?, @direccion = ?,
               @telefono = ?, @referencia = ?, @beneficiarios = ?""",
        nombre,
        id_ubigeo,
        direccion,
        telefono,
        referencia,
        beneficiarios,
    )
