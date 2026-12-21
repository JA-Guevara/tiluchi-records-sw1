"""Router agregado del módulo proyectos_estudio."""

from fastapi import APIRouter

from tiluchi.proyectos_estudio.features.duplicar_proyecto.router import (
    router as duplicar_router,
)
from tiluchi.proyectos_estudio.features.gestionar_proyectos.router import (
    router as proyectos_router,
)
from tiluchi.proyectos_estudio.features.resumen_dashboard.router import (
    router as resumen_router,
)

router = APIRouter()
router.include_router(proyectos_router)
router.include_router(duplicar_router)
router.include_router(resumen_router)
