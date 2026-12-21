"""Router agregado del módulo produccion_videoclip."""

from fastapi import APIRouter

from tiluchi.produccion_videoclip.features.planificar_videoclip.router import (
    router as planificar_router,
)
from tiluchi.produccion_videoclip.features.regenerar_escena.router import (
    router as regenerar_router,
)
from tiluchi.produccion_videoclip.features.revisar_guion.router import (
    router as revisar_router,
)

router = APIRouter()
router.include_router(planificar_router)
router.include_router(revisar_router)
router.include_router(regenerar_router)
