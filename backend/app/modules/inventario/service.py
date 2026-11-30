"""Reglas de negocio del inventario PEPS (HU-11): stock, entradas, salidas y descartes."""

from typing import Any

import pyodbc
from fastapi import HTTPException, status

from app.modules.inventario import repository
from app.modules.inventario.schemas import DescarteLote, EntradaInventario, SalidaInventario


def _insumo_o_404(conn: pyodbc.Connection, id_insumo: int) -> dict[str, Any]:
    insumo = repository.obtener_insumo(conn, id_insumo)
    if insumo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="El insumo indicado no existe en el catálogo.")
    return insumo


def stock(conn: pyodbc.Connection, id_olla: int, solo_alertas: bool) -> dict[str, Any]:
    filas = repository.stock_por_olla(conn, id_olla)
    for fila in filas:
        fila["alerta_stock_bajo"] = fila["stock_actual"] < fila["stock_minimo"]
        fila["faltante_para_minimo"] = max(fila["stock_minimo"] - fila["stock_actual"], 0)
    insumos = [f for f in filas if f["alerta_stock_bajo"]] if solo_alertas else filas
    return {
        "resumen": {
            "insumos_catalogo": len(filas),
            "insumos_con_stock": sum(1 for f in filas if f["stock_actual"] > 0),
            "insumos_stock_bajo": sum(1 for f in filas if f["alerta_stock_bajo"]),
            "insumos_con_vencidos": sum(1 for f in filas if f["stock_vencido"] > 0),
        },
        "insumos": insumos,
    }


def registrar_entrada(
    conn: pyodbc.Connection, id_olla: int, usuario: dict[str, Any], datos: EntradaInventario
) -> dict[str, Any]:
    insumo = _insumo_o_404(conn, datos.id_insumo)
    # RN-08: los insumos perecibles exigen fecha de vencimiento.
    if insumo["requiere_vencimiento"] and datos.fecha_vencimiento is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"El insumo «{insumo['nombre']}» requiere fecha de vencimiento.",
        )
    resultado = repository.registrar_entrada(
        conn,
        id_olla,
        datos.id_insumo,
        usuario["id_usuario"],
        datos.cantidad,
        datos.fecha_vencimiento,
        datos.motivo or "Ingreso manual de inventario",
    )
    return {
        "mensaje": f"Entrada registrada: {datos.cantidad} {insumo['unidad_base']} de {insumo['nombre']} "
        f"(lote #{resultado.get('codigo_lote')}, movimiento #{resultado.get('codigo_correlativo')}).",
        **resultado,
    }


def registrar_salida(
    conn: pyodbc.Connection, id_olla: int, usuario: dict[str, Any], datos: SalidaInventario
) -> dict[str, Any]:
    insumo = _insumo_o_404(conn, datos.id_insumo)
    ultimo = repository.ultimo_movimiento(conn)
    # RN-10: el procedimiento descuenta primero el lote que vence antes.
    resultado = repository.registrar_salida_peps(
        conn, id_olla, datos.id_insumo, usuario["id_usuario"], datos.cantidad, datos.motivo or "Salida de almacén"
    )
    movimientos = repository.salidas_desde(conn, ultimo, id_olla, datos.id_insumo, usuario["id_usuario"])
    return {
        "mensaje": f"Salida registrada por PEPS: {datos.cantidad} {insumo['unidad_base']} de {insumo['nombre']}. "
        f"Saldo restante: {resultado.get('saldo_restante')} {insumo['unidad_base']}.",
        **resultado,
        "movimientos": movimientos,
    }


def descartar_lote(
    conn: pyodbc.Connection, id_olla: int, usuario: dict[str, Any], datos: DescarteLote
) -> dict[str, Any]:
    # RN-12: todo descarte exige motivo.
    if not datos.motivo.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Debe indicar el motivo del descarte.")
    lote = repository.obtener_lote_de_olla(conn, datos.id_lote, id_olla)
    if lote is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="El lote indicado no existe o no pertenece a su olla.")
    resultado = repository.descartar_lote(conn, id_olla, datos.id_lote, usuario["id_usuario"], datos.motivo)
    return {
        "mensaje": f"El lote #{resultado.get('codigo_lote')} de {lote['nombre']} fue descartado "
        f"({resultado.get('cantidad_descartada')} {lote['unidad_base']}). Movimiento #{resultado.get('codigo_correlativo')}.",
        **resultado,
    }
