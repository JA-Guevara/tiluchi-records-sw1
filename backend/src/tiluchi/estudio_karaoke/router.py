"""Router agregado del módulo estudio_karaoke."""

from fastapi import APIRouter

from tiluchi.estudio_karaoke.features.exportar_subtitulos.router import (
    router as exportar_router,
)
from tiluchi.estudio_karaoke.features.generar_mezcla.router import router as mezcla_router
from tiluchi.estudio_karaoke.features.planificar_karaoke.router import (
    router as planificar_router,
)
from tiluchi.estudio_karaoke.features.revisar_letra.router import router as revisar_router

router = APIRouter()
router.include_router(planificar_router)
router.include_router(revisar_router)
router.include_router(mezcla_router)
router.include_router(exportar_router)
