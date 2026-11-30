"""Consultas SQL de autenticación: credenciales, intentos fallidos y registro de dirigentas."""

from typing import Any

import pyodbc

from app.config.database import consultar, consultar_uno, ejecutar, ejecutar_sp
from app.shared.security import SQL_USUARIO_ACTUAL


def obtener_usuario(conn: pyodbc.Connection, id_usuario: int) -> dict[str, Any] | None:
    return consultar_uno(conn, SQL_USUARIO_ACTUAL, id_usuario)


def buscar_credencial(conn: pyodbc.Connection, username: str) -> dict[str, Any] | None:
    return consultar_uno(
        conn,
        """SELECT id_usuario, password_hash, intentos_fallidos, bloqueado_hasta,
                  CASE WHEN bloqueado_hasta > SYSDATETIME()
                       THEN DATEDIFF(SECOND, SYSDATETIME(), bloqueado_hasta) ELSE 0 END AS segundos_bloqueo
           FROM dbo.usuarios WHERE username = ?""",
        username,
    )


def reiniciar_intentos(conn: pyodbc.Connection, id_usuario: int) -> int:
    return ejecutar(
        conn,
        "UPDATE dbo.usuarios SET intentos_fallidos = 0, bloqueado_hasta = NULL WHERE id_usuario = ?",
        id_usuario,
    )


def registrar_intento_fallido(conn: pyodbc.Connection, id_usuario: int, max_intentos: int, minutos_bloqueo: int) -> int:
    """Suma un intento fallido; al llegar al máximo bloquea la cuenta. Devuelve los intentos acumulados."""
    return ejecutar_sp(
        conn,
        """UPDATE dbo.usuarios
           SET intentos_fallidos = intentos_fallidos + 1,
               bloqueado_hasta = CASE WHEN intentos_fallidos + 1 >= ?
                                      THEN DATEADD(MINUTE, ?, SYSDATETIME()) ELSE NULL END
           OUTPUT inserted.intentos_fallidos
           WHERE id_usuario = ?""",
        max_intentos,
        minutos_bloqueo,
        id_usuario,
    )["intentos_fallidos"]


def crear_cuenta_dirigenta(
    conn: pyodbc.Connection,
    nombre_completo: str,
    username: str,
    telefono: str,
    password_hash: str,
    nombre_olla: str,
    id_ubigeo: int,
    direccion: str,
    referencia: str | None,
) -> dict[str, Any]:
    return ejecutar_sp(
        conn,
        """EXEC dbo.sp_CrearCuentaDirigenta
            @nombre_completo = ?, @username = ?, @telefono = ?, @password_hash = ?,
            @nombre_olla = ?, @id_ubigeo = ?, @direccion = ?, @referencia = ?""",
        nombre_completo,
        username,
        telefono,
        password_hash,
        nombre_olla,
        id_ubigeo,
        direccion,
        referencia,
    )


def usuarios_con_hash_pendiente(conn: pyodbc.Connection) -> list[dict[str, Any]]:
    return consultar(conn, "SELECT id_usuario, username, rol FROM dbo.usuarios WHERE password_hash = 'PENDING_HASH'")


def guardar_hash_pendiente(conn: pyodbc.Connection, id_usuario: int, password_hash: str) -> int:
    return ejecutar(
        conn,
        "UPDATE dbo.usuarios SET password_hash = ? WHERE id_usuario = ? AND password_hash = 'PENDING_HASH'",
        password_hash,
        id_usuario,
    )
