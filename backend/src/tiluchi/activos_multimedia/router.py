"""Router agregado del módulo activos_multimedia."""

from fastapi import APIRouter

from tiluchi.activos_multimedia.features.gestionar_activos.router import (
    router as gestionar_router,
)
from tiluchi.activos_multimedia.features.limpiar_temporales.router import (
    router as limpiar_router,
)
from tiluchi.activos_multimedia.features.recortar_activo.router import (
    router as recortar_router,
)
from tiluchi.activos_multimedia.features.subir_activo.router import router as subir_router

router = APIRouter()
router.include_router(subir_router)
router.include_router(gestionar_router)
router.include_router(recortar_router)
router.include_router(limpiar_router)
