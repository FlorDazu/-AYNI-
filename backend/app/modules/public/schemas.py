"""DTOs del portal público (HU-04)."""

from pydantic import Field, field_validator

from app.shared.schemas import EsquemaBase, texto_opcional, validar_telefono


class OllaRegistro(EsquemaBase):
    nombre: str = Field(..., min_length=3, max_length=150)
    id_ubigeo: int = Field(..., gt=0)
    direccion: str = Field(..., min_length=5, max_length=250)
    telefono: str
    referencia: str | None = Field(default=None, max_length=250)
    beneficiarios: int = Field(default=0, ge=0, le=100000)

    @field_validator("telefono")
    @classmethod
    def validar_telefono(cls, v: str) -> str:
        return validar_telefono(v)  # type: ignore[return-value]

    @field_validator("referencia")
    @classmethod
    def limpiar_referencia(cls, v: str | None) -> str | None:
        return texto_opcional(v)
