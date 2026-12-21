"""Router agregado del módulo notificaciones."""

from fastapi import APIRouter

from tiluchi.notificaciones.features.bandeja_avisos.router import router as bandeja_router
from tiluchi.notificaciones.features.dispositivos_push.router import router as dispositivos_router
from tiluchi.notificaciones.features.preferencias_avisos.router import router as preferencias_router

router = APIRouter()
router.include_router(bandeja_router)
router.include_router(dispositivos_router)
router.include_router(preferencias_router)
