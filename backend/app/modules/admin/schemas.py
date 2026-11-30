"""DTOs de administración (HU-14)."""

from pydantic import Field, field_validator, model_validator

from app.shared.schemas import EsquemaBase, validar_telefono


class OllaEstadoAdmin(EsquemaBase):
    activada: bool


class UsuarioAdminUpdate(EsquemaBase):
    activo: bool | None = None
    nombre_completo: str | None = Field(default=None, min_length=3, max_length=150)
    telefono: str | None = None
    desbloquear: bool | None = Field(default=None, description="true = reinicia intentos fallidos y quita el bloqueo")

    @field_validator("telefono")
    @classmethod
    def validar_telefono(cls, v: str | None) -> str | None:
        return validar_telefono(v, obligatorio=False)

    @model_validator(mode="after")
    def al_menos_un_campo(self) -> "UsuarioAdminUpdate":
        if not self.model_fields_set:
            raise ValueError("Debe enviar al menos un dato para actualizar el usuario.")
        return self
