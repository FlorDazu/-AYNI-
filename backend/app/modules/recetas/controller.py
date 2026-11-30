"""HU-12: Calculadora de recetas locales, despacho atómico y recetario nutricional (API Ninjas)."""

import pyodbc
from fastapi import APIRouter, Depends, Query

from app.config.database import get_db
from app.modules.recetas import externas_service, service
from app.modules.recetas.schemas import DespacharReceta
from app.shared.security import get_id_olla_contexto, get_usuario_actual

router = APIRouter(prefix="/api/recetas", tags=["Recetas"])


@router.get("", summary="Recetas activas con ingredientes, cálculo proporcional y stock vigente")
def listar_recetas(
    raciones: int | None = Query(default=None, gt=0, le=10000, description="Raciones a preparar (por defecto: raciones base)"),
    id_olla: int = Depends(get_id_olla_contexto),
    conn: pyodbc.Connection = Depends(get_db),
):
    return service.listar_recetas(conn, id_olla, raciones)


@router.post("/despachar", summary="Servir receta: descuenta todos los ingredientes por PEPS o revierte todo")
def despachar(
    datos: DespacharReceta,
    usuario: dict = Depends(get_usuario_actual),
    id_olla: int = Depends(get_id_olla_contexto),
    conn: pyodbc.Connection = Depends(get_db),
):
    return service.despachar(conn, id_olla, usuario, datos)


@router.get("/externas", summary="Sugerencias de recetas con información nutricional (API Ninjas)")
async def recetas_externas(
    q: str = Query(..., min_length=2, max_length=80, description="Ej.: lentejas, pollo, arroz, papa, atún, fideo, sopa"),
    _: dict = Depends(get_usuario_actual),
):
    return await externas_service.buscar_recetas_externas(q)
