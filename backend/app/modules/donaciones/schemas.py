"""DTOs de donantes y donaciones (HU-09 / HU-10)."""

import re
from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import Field, field_validator, model_validator

from app.shared.schemas import EsquemaBase, texto_opcional, validar_telefono

TipoDonante = Literal["PERSONA_NATURAL", "EMPRESA", "MERCADO", "INSTITUCION"]


class DonanteCrear(EsquemaBase):
    tipo_donante: TipoDonante
    nombre_razon_social: str = Field(..., min_length=2, max_length=150)
    documento: str | None = Field(default=None, max_length=20)
    telefono: str | None = None
    direccion: str | None = Field(default=None, max_length=250)
    es_frecuente: bool = False

    @field_validator("tipo_donante", mode="before")
    @classmethod
    def mayusculas(cls, v):
        return v.strip().upper() if isinstance(v, str) else v

    @field_validator("documento")
    @classmethod
    def validar_documento(cls, v: str | None) -> str | None:
        v = texto_opcional(v)
        if v is not None and not re.match(r"^[A-Za-z0-9\-]{4,20}$", v):
            raise ValueError("El documento solo puede contener letras, números o guiones (entre 4 y 20 caracteres).")
        return v

    @field_validator("telefono")
    @classmethod
    def validar_telefono(cls, v: str | None) -> str | None:
        return validar_telefono(v, obligatorio=False)

    @field_validator("direccion")
    @classmethod
    def limpiar_direccion(cls, v: str | None) -> str | None:
        return texto_opcional(v)


class ItemDonacion(EsquemaBase):
    id_insumo: int = Field(..., gt=0)
    cantidad: Decimal = Field(..., gt=0, le=Decimal("99999999.99"), decimal_places=2)
    fecha_vencimiento: date | None = None

    @field_validator("fecha_vencimiento")
    @classmethod
    def no_vencido(cls, v: date | None) -> date | None:
        if v is not None and v < date.today():
            raise ValueError("No se puede ingresar un insumo con fecha de vencimiento pasada.")
        return v


class DonacionCrear(EsquemaBase):
    tipo_donacion: Literal["ESPECIE", "MONETARIA"]
    id_donante: int | None = Field(default=None, gt=0)
    monto_soles: Decimal | None = Field(default=None, ge=0, le=Decimal("99999999.99"), decimal_places=2)
    comprobante: str | None = Field(default=None, max_length=80)
    descripcion: str = Field(..., min_length=3, max_length=300)
    items: list[ItemDonacion] = Field(default_factory=list, max_length=100)

    @field_validator("tipo_donacion", mode="before")
    @classmethod
    def mayusculas(cls, v):
        return v.strip().upper() if isinstance(v, str) else v

    @field_validator("comprobante")
    @classmethod
    def limpiar_comprobante(cls, v: str | None) -> str | None:
        return texto_opcional(v)

    @model_validator(mode="after")
    def coherencia_por_tipo(self) -> "DonacionCrear":
        if self.tipo_donacion == "MONETARIA":
            if self.monto_soles is None or self.monto_soles <= 0:
                raise ValueError("Para una donación monetaria debe indicar un monto en soles mayor a cero.")
            if self.items:
                raise ValueError("Una donación monetaria no puede incluir insumos. Regístrela como donación en especie.")
        else:
            self.monto_soles = None
        return self
