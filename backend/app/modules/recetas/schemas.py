"""DTOs de recetas (HU-12)."""

from pydantic import Field

from app.shared.schemas import EsquemaBase


class DespacharReceta(EsquemaBase):
    id_receta: int = Field(..., gt=0)
    raciones: int = Field(..., gt=0, le=10000)
