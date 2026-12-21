"""Router agregado del módulo reemplazo_facial."""

from fastapi import APIRouter

from tiluchi.reemplazo_facial.features.analizar_rostros.router import (
    router as analizar_router,
)
from tiluchi.reemplazo_facial.features.planificar_reemplazo.router import (
    router as reemplazar_router,
)
from tiluchi.reemplazo_facial.features.registrar_consentimiento.router import (
    router as registrar_router,
)
from tiluchi.reemplazo_facial.features.revocar_consentimiento.router import (
    router as revocar_router,
)
from tiluchi.reemplazo_facial.features.vista_previa.router import (
    router as vista_previa_router,
)

router = APIRouter()
router.include_router(registrar_router)
router.include_router(revocar_router)
router.include_router(analizar_router)
router.include_router(vista_previa_router)
router.include_router(reemplazar_router)
