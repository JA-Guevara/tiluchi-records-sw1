"""Router agregado del módulo cuentas_acceso."""

from fastapi import APIRouter

from tiluchi.cuentas_acceso.features.cerrar_sesion.router import router as cerrar_sesion_router
from tiluchi.cuentas_acceso.features.eliminar_cuenta.router import router as eliminar_cuenta_router
from tiluchi.cuentas_acceso.features.gestionar_perfil.router import router as perfil_router
from tiluchi.cuentas_acceso.features.iniciar_sesion.router import router as iniciar_sesion_router
from tiluchi.cuentas_acceso.features.recuperar_password.router import router as recuperar_router
from tiluchi.cuentas_acceso.features.registrar_usuario.router import router as registrar_router
from tiluchi.cuentas_acceso.features.renovar_sesion.router import router as renovar_router

router = APIRouter()
router.include_router(registrar_router)
router.include_router(iniciar_sesion_router)
router.include_router(renovar_router)
router.include_router(cerrar_sesion_router)
router.include_router(recuperar_router)
router.include_router(perfil_router)
router.include_router(eliminar_cuenta_router)
