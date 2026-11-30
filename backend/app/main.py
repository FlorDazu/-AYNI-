"""AYNI - API REST para la gestión de Ollas Comunes (punto de entrada).

Ejecutar (sin --reload):
    uv run uvicorn app.main:app --host 127.0.0.1 --port 8000

Estructura:
    config/   variables de entorno y conexión a SQL Server
    shared/   seguridad (JWT y roles), manejo de errores y DTO base
    modules/  un módulo por dominio: controller → service → repository (+ schemas)
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config.settings import settings
from app.modules.admin.controller import router as admin_router
from app.modules.auth.controller import router as auth_router
from app.modules.auth.service import actualizar_hashes_pendientes
from app.modules.donaciones.controller import router as donaciones_router
from app.modules.inventario.controller import router as inventario_router
from app.modules.olla.controller import router as olla_router
from app.modules.public.controller import router as public_router
from app.modules.recetas.controller import router as recetas_router
from app.modules.reportes.controller import router as reportes_router
from app.modules.sistema.controller import VERSION_API
from app.modules.sistema.controller import router as sistema_router
from app.shared.errors import registrar_manejadores

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s [%(name)s] %(message)s")
logger = logging.getLogger("ayni")


@asynccontextmanager
async def lifespan(_: FastAPI):
    for aviso in settings.advertencias():
        logger.warning("Configuración: %s", aviso)
    try:
        actualizar_hashes_pendientes()
    except Exception as exc:  # noqa: BLE001 - la API debe arrancar aunque la BD no esté lista
        logger.warning(
            "No se pudieron inicializar las contraseñas semilla (SQL Server no disponible o script pendiente). "
            "La API seguirá funcionando. Detalle: %s",
            exc,
        )
    yield


app = FastAPI(
    title="AYNI API - Ollas Comunes",
    description="Backend de la plataforma AYNI: portal público, panel de dirigentas, inventario PEPS, "
    "recetas, reportes y administración.",
    version=VERSION_API,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)

registrar_manejadores(app)

for router in (
    public_router,
    auth_router,
    olla_router,
    donaciones_router,
    inventario_router,
    recetas_router,
    reportes_router,
    admin_router,
    sistema_router,
):
    app.include_router(router)
