"""Router agregado del módulo orquestacion_procesos."""

from fastapi import APIRouter

from tiluchi.orquestacion_procesos.features.consultar_procesos.router import (
    router as consultar_router,
)
from tiluchi.orquestacion_procesos.features.controlar_proceso.router import (
    router as controlar_router,
)
from tiluchi.orquestacion_procesos.features.crear_proceso.router import router as crear_router

router = APIRouter()
router.include_router(crear_router)
router.include_router(consultar_router)
router.include_router(controlar_router)
