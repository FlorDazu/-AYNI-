"""Reglas de negocio de recetas locales (HU-12): cálculo proporcional y despacho atómico (RN-14)."""

from decimal import ROUND_HALF_UP, Decimal
from typing import Any

import pyodbc
from fastapi import HTTPException, status

from app.modules.recetas import repository
from app.modules.recetas.schemas import DespacharReceta

CENTESIMA = Decimal("0.01")


def _cantidad_requerida(cantidad_base: Decimal, raciones: int, raciones_base: int) -> Decimal:
    """Misma fórmula que sp_DespacharRecetaAtomica (redondeo a 2 decimales, mínimo 0.01)."""
    valor = (Decimal(cantidad_base) * raciones / Decimal(raciones_base)).quantize(CENTESIMA, rounding=ROUND_HALF_UP)
    return max(valor, CENTESIMA)


def _armar_recetas(filas: list[dict[str, Any]], raciones: int | None) -> list[dict[str, Any]]:
    recetas: dict[int, dict[str, Any]] = {}
    for fila in filas:
        receta = recetas.setdefault(
            fila["id_receta"],
            {
                "id_receta": fila["id_receta"],
                "nombre": fila["nombre"],
                "descripcion": fila["descripcion"],
                "raciones_base": fila["raciones_base"],
                "raciones_calculadas": raciones or fila["raciones_base"],
                "ingredientes": [],
            },
        )
        if fila["id_insumo"] is None:
            continue
        requerida = _cantidad_requerida(fila["cantidad_base"], receta["raciones_calculadas"], fila["raciones_base"])
        stock = Decimal(fila["stock_vigente"])
        receta["ingredientes"].append(
            {
                "id_insumo": fila["id_insumo"],
                "insumo": fila["insumo"],
                "unidad_base": fila["unidad_base"],
                "cantidad_base": fila["cantidad_base"],
                "cantidad_requerida": requerida,
                "stock_vigente": stock,
                "alcanza": stock >= requerida,
                "faltante": max(requerida - stock, Decimal("0")),
            }
        )

    for receta in recetas.values():
        ingredientes = receta["ingredientes"]
        receta["se_puede_preparar"] = bool(ingredientes) and all(i["alcanza"] for i in ingredientes)
        if ingredientes:
            receta["raciones_maximas"] = int(
                min(i["stock_vigente"] * receta["raciones_base"] / Decimal(i["cantidad_base"]) for i in ingredientes)
            )
        else:
            receta["raciones_maximas"] = 0
    return list(recetas.values())


def listar_recetas(conn: pyodbc.Connection, id_olla: int, raciones: int | None) -> list[dict[str, Any]]:
    return _armar_recetas(repository.recetas_con_stock(conn, id_olla), raciones)


def despachar(conn: pyodbc.Connection, id_olla: int, usuario: dict[str, Any], datos: DespacharReceta) -> dict[str, Any]:
    filas = repository.receta_con_stock(conn, id_olla, datos.id_receta)
    if not filas:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="La receta seleccionada no existe o no está activa.")
    receta = _armar_recetas(filas, datos.raciones)[0]
    if not receta["ingredientes"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="La receta no tiene ingredientes configurados.")

    faltantes = [i for i in receta["ingredientes"] if not i["alcanza"]]
    if faltantes:
        detalle = ", ".join(f"{i['faltante']} {i['unidad_base']} de {i['insumo']}" for i in faltantes)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"No hay stock vigente suficiente para preparar {datos.raciones} raciones de «{receta['nombre']}». "
            f"Falta: {detalle}. No se descontó ningún insumo. Puede preparar como máximo {receta['raciones_maximas']} raciones.",
        )

    resultado = repository.despachar_receta(conn, id_olla, datos.id_receta, usuario["id_usuario"], datos.raciones)
    return {
        "mensaje": f"Se sirvieron {datos.raciones} raciones de «{receta['nombre']}». "
        "Los ingredientes fueron descontados del almacén por PEPS.",
        **resultado,
        "ingredientes_descontados": [
            {"id_insumo": i["id_insumo"], "insumo": i["insumo"], "cantidad": i["cantidad_requerida"], "unidad_base": i["unidad_base"]}
            for i in receta["ingredientes"]
        ],
    }
