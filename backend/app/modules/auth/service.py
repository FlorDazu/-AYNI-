"""Reglas de negocio de autenticación: registro en 1 paso, login con bloqueo temporal (RN-06) y perfil."""

import logging
from typing import Any

import pyodbc
from fastapi import HTTPException, status

from app.config.database import obtener_conexion
from app.modules.auth import repository
from app.modules.auth.schemas import LoginRequest, RegistroOllaCuenta
from app.modules.olla.repository import obtener_resumen as obtener_olla_resumen
from app.shared.security import (
    MAX_INTENTOS_FALLIDOS,
    MINUTOS_BLOQUEO,
    crear_token,
    hash_password,
    verificar_password,
)

logger = logging.getLogger("ayni")

PASSWORDS_SEMILLA = {
    "admin@ayni.org": "Admin1234!",
    "dirigenta@ayni.org": "Dirigenta1234!",
    "maria.condori@ayni.org": "Dirigenta1234!",
}


def _perfil(usuario: dict[str, Any]) -> dict[str, Any]:
    return {
        "id_usuario": usuario["id_usuario"],
        "nombre_completo": usuario["nombre_completo"],
        "username": usuario["username"],
        "telefono": usuario["telefono"],
        "rol": usuario["rol"],
        "id_olla": usuario["id_olla"],
    }


def _respuesta_sesion(conn: pyodbc.Connection, usuario: dict[str, Any], mensaje: str) -> dict[str, Any]:
    olla = obtener_olla_resumen(conn, usuario["id_olla"]) if usuario["id_olla"] else None
    return {
        "mensaje": mensaje,
        "access_token": crear_token(usuario),
        "token_type": "bearer",
        "rol": usuario["rol"],
        "usuario": _perfil(usuario),
        "olla": olla,
    }


def registrar_olla_y_cuenta(conn: pyodbc.Connection, datos: RegistroOllaCuenta) -> dict[str, Any]:
    creado = repository.crear_cuenta_dirigenta(
        conn,
        datos.nombre_completo,
        datos.username,
        datos.telefono,
        hash_password(datos.password),
        datos.nombre_olla,
        datos.id_ubigeo,
        datos.direccion,
        datos.referencia,
    )
    if not creado.get("id_usuario"):
        raise HTTPException(status_code=500, detail="No se pudo completar el registro. Intente nuevamente.")

    usuario = repository.obtener_usuario(conn, creado["id_usuario"])
    return _respuesta_sesion(
        conn,
        usuario,
        f"¡Bienvenida a AYNI! Su cuenta y la olla {creado['codigo_unico']} fueron creadas y ya están activas.",
    )


def iniciar_sesion(conn: pyodbc.Connection, datos: LoginRequest) -> dict[str, Any]:
    credencial = repository.buscar_credencial(conn, datos.username)
    error_credenciales = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED, detail="Usuario o contraseña incorrectos."
    )
    if credencial is None:
        raise error_credenciales

    if credencial["segundos_bloqueo"] > 0:
        minutos = max(1, -(-credencial["segundos_bloqueo"] // 60))
        raise HTTPException(
            status_code=status.HTTP_423_LOCKED,
            detail=f"Su cuenta está bloqueada temporalmente por intentos fallidos. Intente nuevamente en {minutos} minuto(s).",
        )

    if credencial["bloqueado_hasta"] is not None:
        # El bloqueo anterior ya venció: se reinicia el contador.
        repository.reiniciar_intentos(conn, credencial["id_usuario"])

    if not verificar_password(datos.password, credencial["password_hash"]):
        intentos = repository.registrar_intento_fallido(
            conn, credencial["id_usuario"], MAX_INTENTOS_FALLIDOS, MINUTOS_BLOQUEO
        )
        if intentos >= MAX_INTENTOS_FALLIDOS:
            raise HTTPException(
                status_code=status.HTTP_423_LOCKED,
                detail=f"Ha superado {MAX_INTENTOS_FALLIDOS} intentos fallidos. Su cuenta quedó bloqueada por {MINUTOS_BLOQUEO} minutos.",
            )
        restantes = MAX_INTENTOS_FALLIDOS - intentos
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Usuario o contraseña incorrectos. Le quedan {restantes} intento(s) antes del bloqueo temporal.",
        )

    usuario = repository.obtener_usuario(conn, credencial["id_usuario"])
    if not usuario["activo"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Su cuenta está desactivada. Comuníquese con el administrador de AYNI.",
        )
    if usuario["id_olla"] is not None and not usuario["olla_activada"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Su olla común está desactivada. Comuníquese con el administrador de AYNI para reactivarla.",
        )

    repository.reiniciar_intentos(conn, usuario["id_usuario"])
    return _respuesta_sesion(conn, usuario, f"Bienvenida(o), {usuario['nombre_completo']}.")


def perfil(conn: pyodbc.Connection, usuario: dict[str, Any]) -> dict[str, Any]:
    olla = obtener_olla_resumen(conn, usuario["id_olla"]) if usuario["id_olla"] else None
    return {**_perfil(usuario), "activo": bool(usuario["activo"]), "fecha_creacion": usuario["fecha_creacion"], "olla": olla}


def actualizar_hashes_pendientes() -> None:
    """Al arrancar: reemplaza password_hash = 'PENDING_HASH' de los usuarios semilla por hashes bcrypt reales."""
    conn = obtener_conexion()
    try:
        pendientes = repository.usuarios_con_hash_pendiente(conn)
        for usuario in pendientes:
            username = usuario["username"].lower()
            clave = PASSWORDS_SEMILLA.get(username, "Admin1234!" if usuario["rol"] == "ADMIN" else "Dirigenta1234!")
            repository.guardar_hash_pendiente(conn, usuario["id_usuario"], hash_password(clave))
            logger.info("Contraseña semilla inicializada para %s", username)
        if not pendientes:
            logger.info("Conexión a SQL Server correcta. No hay contraseñas pendientes por inicializar.")
    finally:
        conn.close()
