"""Router agregado del módulo administracion."""

from fastapi import APIRouter

from tiluchi.administracion.features.consultar_auditoria.router import (
    router as auditoria_router,
)
from tiluchi.administracion.features.estado_sistema.router import router as sistema_router
from tiluchi.administracion.features.gestionar_limites.router import router as limites_router
from tiluchi.administracion.features.gestionar_usuarios.router import router as usuarios_router

router = APIRouter()
router.include_router(usuarios_router)
router.include_router(sistema_router)
router.include_router(limites_router)
router.include_router(auditoria_router)
