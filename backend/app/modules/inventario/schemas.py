"""DTOs del inventario PEPS (HU-11)."""

from datetime import date
from decimal import Decimal

from pydantic import Field, field_validator

from app.shared.schemas import EsquemaBase


class EntradaInventario(EsquemaBase):
    id_insumo: int = Field(..., gt=0)
    cantidad: Decimal = Field(..., gt=0, le=Decimal("99999999.99"), decimal_places=2)
    fecha_vencimiento: date | None = None
    motivo: str | None = Field(default=None, max_length=250)

    @field_validator("fecha_vencimiento")
    @classmethod
    def no_vencido(cls, v: date | None) -> date | None:
        if v is not None and v < date.today():
            raise ValueError("No se puede ingresar un insumo con fecha de vencimiento pasada.")
        return v


class SalidaInventario(EsquemaBase):
    id_insumo: int = Field(..., gt=0)
    cantidad: Decimal = Field(..., gt=0, le=Decimal("99999999.99"), decimal_places=2)
    motivo: str | None = Field(default=None, max_length=250)


class DescarteLote(EsquemaBase):
    id_lote: int = Field(..., gt=0)
    motivo: str = Field(..., min_length=5, max_length=250, description="Motivo obligatorio del descarte")
