"""HU-06 / HU-07: Registro de dirigenta en 1 paso, login con bloqueo temporal y perfil."""

import pyodbc
from fastapi import APIRouter, Depends, status

from app.config.database import get_db
from app.modules.auth import service
from app.modules.auth.schemas import LoginRequest, RegistroOllaCuenta
from app.shared.security import get_usuario_actual

router = APIRouter(prefix="/api/auth", tags=["Autenticación"])


@router.post(
    "/registro-olla",
    status_code=status.HTTP_201_CREATED,
    summary="Crear cuenta de dirigenta + olla común en un solo paso",
)
@router.post(
    "/activar",
    status_code=status.HTTP_201_CREATED,
    summary="Alias de /registro-olla",
    include_in_schema=True,
)
def registrar_olla_y_cuenta(datos: RegistroOllaCuenta, conn: pyodbc.Connection = Depends(get_db)):
    return service.registrar_olla_y_cuenta(conn, datos)


@router.post("/login", summary="Iniciar sesión (usuario o correo + contraseña)")
def login(datos: LoginRequest, conn: pyodbc.Connection = Depends(get_db)):
    return service.iniciar_sesion(conn, datos)


@router.get("/me", summary="Perfil del usuario autenticado")
def me(usuario: dict = Depends(get_usuario_actual), conn: pyodbc.Connection = Depends(get_db)):
    return service.perfil(conn, usuario)
