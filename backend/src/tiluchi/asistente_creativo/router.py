"""Router agregado del módulo asistente_creativo."""

from fastapi import APIRouter

from tiluchi.asistente_creativo.features.conversar_asistente.router import (
    router as conversar_router,
)
from tiluchi.asistente_creativo.features.gestionar_conversaciones.router import (
    router as conversaciones_router,
)
from tiluchi.asistente_creativo.features.sugerir_contenido.router import (
    router as sugerir_router,
)

router = APIRouter()
router.include_router(conversar_router)
router.include_router(conversaciones_router)
router.include_router(sugerir_router)
