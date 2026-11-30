"""DTOs de autenticación (HU-06 / HU-07)."""

import re

from pydantic import Field, field_validator

from app.shared.schemas import EsquemaBase, texto_opcional, validar_telefono


class LoginRequest(EsquemaBase):
    username: str = Field(..., min_length=3, max_length=100, description="Usuario o correo electrónico")
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("username")
    @classmethod
    def normalizar_usuario(cls, v: str) -> str:
        return v.lower()


class RegistroOllaCuenta(EsquemaBase):
    """Cuenta de dirigenta + olla común en un solo envío."""

    nombre_completo: str = Field(..., min_length=3, max_length=150)
    username: str = Field(..., min_length=3, max_length=100, description="Usuario o correo electrónico")
    telefono: str
    password: str = Field(..., min_length=8, max_length=72)
    nombre_olla: str = Field(..., min_length=3, max_length=150)
    id_ubigeo: int = Field(..., gt=0)
    direccion: str = Field(..., min_length=5, max_length=250)
    referencia: str | None = Field(default=None, max_length=250)

    @field_validator("username")
    @classmethod
    def validar_usuario(cls, v: str) -> str:
        v = v.lower()
        if " " in v:
            raise ValueError("El usuario o correo no debe contener espacios.")
        if "@" in v and not re.match(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", v):
            raise ValueError("El correo electrónico no tiene un formato válido (ejemplo: nombre@correo.com).")
        return v

    @field_validator("telefono")
    @classmethod
    def validar_telefono(cls, v: str) -> str:
        return validar_telefono(v)  # type: ignore[return-value]

    @field_validator("password")
    @classmethod
    def validar_password(cls, v: str) -> str:
        if not re.search(r"[A-Za-z]", v) or not re.search(r"\d", v):
            raise ValueError("La contraseña debe tener al menos 8 caracteres e incluir letras y números.")
        return v

    @field_validator("referencia")
    @classmethod
    def limpiar_referencia(cls, v: str | None) -> str | None:
        return texto_opcional(v)
