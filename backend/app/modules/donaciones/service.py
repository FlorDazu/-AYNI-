"""Reglas de negocio de donantes y donaciones (HU-09 / HU-10, RN-15)."""

from typing import Any

import pyodbc
from fastapi import HTTPException, status

from app.modules.donaciones import repository
from app.modules.donaciones.schemas import DonacionCrear, DonanteCrear


def crear_donante(conn: pyodbc.Connection, id_olla: int, datos: DonanteCrear) -> dict[str, Any]:
    if datos.documento and repository.existe_documento(conn, id_olla, datos.documento):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Ya existe un donante registrado con el documento {datos.documento} en su olla.",
        )
    id_donante = repository.crear_donante(
        conn,
        id_olla,
        datos.tipo_donante,
        datos.nombre_razon_social,
        datos.documento,
        datos.telefono,
        datos.direccion,
        datos.es_frecuente,
    )
    donante = repository.obtener_donante(conn, id_olla, id_donante)
    return {"mensaje": f"El donante «{datos.nombre_razon_social}» fue registrado correctamente.", "donante": donante}


def listar_donaciones(
    conn: pyodbc.Connection, id_olla: int, tipo_donacion: str | None, id_donante: int | None
) -> list[dict[str, Any]]:
    """Donaciones de la olla, cada una con los lotes (productos) que ingresó."""
    donaciones = repository.listar_donaciones(conn, id_olla, tipo_donacion, id_donante)
    por_donacion: dict[int, list] = {}
    for item in repository.lotes_de_donaciones(conn, id_olla):
        por_donacion.setdefault(item.pop("id_donacion"), []).append(item)
    for donacion in donaciones:
        donacion["items"] = por_donacion.get(donacion["id_donacion"], [])
    return donaciones


def crear_donacion(
    conn: pyodbc.Connection, id_olla: int, usuario: dict[str, Any], datos: DonacionCrear
) -> dict[str, Any]:
    if datos.id_donante and not repository.donante_pertenece_a_olla(conn, datos.id_donante, id_olla):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="El donante indicado no pertenece a su olla.")

    if datos.items:
        insumos = repository.insumos_por_id(conn, sorted({item.id_insumo for item in datos.items}))
        for posicion, item in enumerate(datos.items, start=1):
            insumo = insumos.get(item.id_insumo)
            if insumo is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"El insumo del ítem {posicion} no existe en el catálogo.",
                )
            if insumo["requiere_vencimiento"] and item.fecha_vencimiento is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"El insumo «{insumo['nombre']}» requiere fecha de vencimiento.",
                )

    # RN-15: la donación en especie genera sus lotes; la monetaria no altera el stock.
    id_donacion, lotes_creados = repository.registrar_donacion(conn, id_olla, usuario["id_usuario"], datos)

    if datos.tipo_donacion == "MONETARIA":
        mensaje = f"Donación monetaria de S/ {datos.monto_soles:.2f} registrada correctamente."
    elif lotes_creados:
        mensaje = f"Donación en especie registrada. Se ingresaron {len(lotes_creados)} lote(s) al inventario."
    else:
        mensaje = "Donación en especie registrada correctamente."
    return {"mensaje": mensaje, "id_donacion": id_donacion, "lotes": lotes_creados}
