"""DTOs del panel de la dirigenta (HU-08)."""

from pydantic import Field, model_validator

from app.shared.schemas import EsquemaBase


class EstadoDiario(EsquemaBase):
    atiende_hoy: bool | None = None
    recibe_frescos: bool | None = None
    beneficiarios: int | None = Field(default=None, ge=0, le=100000)
    necesidades_urgentes: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def al_menos_un_campo(self) -> "EstadoDiario":
        if not self.model_fields_set:
            raise ValueError("Debe enviar al menos un dato para actualizar el estado diario.")
        return self
