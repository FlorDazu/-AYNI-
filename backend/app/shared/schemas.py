"""Base y validadores comunes de los DTOs (esquemas Pydantic) de todos los módulos.

Cada módulo define sus propios DTOs en `app/modules/<modulo>/schemas.py`
heredando de `EsquemaBase`; los mensajes de validación se escriben en español
como `ValueError` y `app/shared/errors.py` los formatea (HU-05).
"""

import re

from pydantic import BaseModel, ConfigDict

_RE_TELEFONO = re.compile(r"^\+?\d{6,15}$")


class EsquemaBase(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="ignore")


def validar_telefono(valor: str | None, obligatorio: bool = True) -> str | None:
    if valor is None or valor == "":
        if obligatorio:
            raise ValueError("El teléfono es obligatorio.")
        return None
    limpio = re.sub(r"[\s\-()]", "", valor)
    if not _RE_TELEFONO.match(limpio):
        raise ValueError("El teléfono debe contener solo números (entre 6 y 15 dígitos), por ejemplo 987654321.")
    return limpio


def texto_opcional(valor: str | None) -> str | None:
    if valor is None:
        return None
    valor = valor.strip()
    return valor or None
