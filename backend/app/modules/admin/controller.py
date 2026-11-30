"""HU-14: Gestión total del administrador (ollas y usuarios). Solo rol ADMIN."""

import pyodbc
from fastapi import APIRouter, Depends, Query

from app.config.database import get_db
from app.modules.admin import repository, service
from app.modules.admin.schemas import OllaEstadoAdmin, UsuarioAdminUpdate
from app.shared.security import requiere_admin

router = APIRouter(prefix="/api/admin", tags=["Administración"], dependencies=[Depends(requiere_admin)])


@router.get("/ollas", summary="Todas las ollas (activas e inactivas)")
def listar_ollas(
    activada: bool | None = Query(default=None),
    q: str | None = Query(default=None, max_length=100, description="Buscar por nombre o código"),
    conn: pyodbc.Connection = Depends(get_db),
):
    return repository.listar_ollas(conn, activada, q)


@router.patch("/ollas/{id_olla}/estado", summary="Activar o desactivar una olla")
def cambiar_estado_olla(id_olla: int, datos: OllaEstadoAdmin, conn: pyodbc.Connection = Depends(get_db)):
    return service.cambiar_estado_olla(conn, id_olla, datos)


@router.get("/usuarios", summary="Todos los usuarios con su olla, rol y estado de bloqueo")
def listar_usuarios(
    rol: str | None = Query(default=None, description="ADMIN o DIRIGENTA"),
    activo: bool | None = Query(default=None),
    q: str | None = Query(default=None, max_length=100, description="Buscar por nombre o usuario"),
    conn: pyodbc.Connection = Depends(get_db),
):
    return repository.listar_usuarios(conn, rol, activo, q)


@router.patch("/usuarios/{id_usuario}", summary="Activar/desactivar, editar datos o desbloquear un usuario")
def actualizar_usuario(
    id_usuario: int,
    datos: UsuarioAdminUpdate,
    admin: dict = Depends(requiere_admin),
    conn: pyodbc.Connection = Depends(get_db),
):
    return service.actualizar_usuario(conn, id_usuario, datos, admin)
