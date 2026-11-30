"""Reglas de negocio del administrador (HU-14): activar ollas y gestionar usuarios."""

from typing import Any

import pyodbc
from fastapi import HTTPException, status

from app.modules.admin import repository
from app.modules.admin.schemas import OllaEstadoAdmin, UsuarioAdminUpdate


def cambiar_estado_olla(conn: pyodbc.Connection, id_olla: int, datos: OllaEstadoAdmin) -> dict[str, Any]:
    if repository.cambiar_estado_olla(conn, id_olla, datos.activada) == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="La olla común indicada no existe.")
    olla = repository.obtener_olla(conn, id_olla)
    accion = "activada y visible en el portal" if datos.activada else "desactivada; ya no es visible y sus usuarias no podrán ingresar"
    return {"mensaje": f"La olla {olla['codigo_unico']} fue {accion}.", "olla": olla}


def actualizar_usuario(
    conn: pyodbc.Connection, id_usuario: int, datos: UsuarioAdminUpdate, admin: dict[str, Any]
) -> dict[str, Any]:
    if not repository.existe_usuario(conn, id_usuario):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="El usuario indicado no existe.")

    campos = datos.model_fields_set
    if "activo" in campos and datos.activo is False and id_usuario == admin["id_usuario"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No puede desactivar su propia cuenta de administrador.")

    asignaciones: list[str] = []
    params: list = []
    acciones: list[str] = []
    if "activo" in campos and datos.activo is not None:
        asignaciones.append("activo = ?")
        params.append(datos.activo)
        acciones.append("activado" if datos.activo else "desactivado")
    if "nombre_completo" in campos and datos.nombre_completo:
        asignaciones.append("nombre_completo = ?")
        params.append(datos.nombre_completo)
        acciones.append("nombre actualizado")
    if "telefono" in campos:
        asignaciones.append("telefono = ?")
        params.append(datos.telefono)
        acciones.append("teléfono actualizado")
    if datos.desbloquear:
        asignaciones.extend(["intentos_fallidos = 0", "bloqueado_hasta = NULL"])
        acciones.append("desbloqueado")

    if not asignaciones:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No se envió ningún cambio para aplicar.")

    repository.actualizar_usuario(conn, id_usuario, asignaciones, params)
    usuario = repository.obtener_usuario(conn, id_usuario)
    return {"mensaje": f"Usuario {usuario['username']}: {', '.join(acciones)}.", "usuario": usuario}
