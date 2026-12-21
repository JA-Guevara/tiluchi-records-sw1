from fastapi import APIRouter, Depends, Request, Response

from tiluchi.cuentas_acceso.contenedor import servicio_cerrar_sesion
from tiluchi.cuentas_acceso.features.cerrar_sesion.schemas import CierreSesionSalida
from tiluchi.cuentas_acceso.features.cerrar_sesion.service import ServicioCerrarSesion
from tiluchi.shared.presentation.dependencias import (
    NOMBRE_COOKIE_REFRESH,
    UsuarioAutenticado,
    obtener_usuario_actual,
)

router = APIRouter(prefix="/auth", tags=["Cuentas y Acceso"])


@router.delete("/sesion", response_model=CierreSesionSalida)
def cerrar_sesion_actual(
    request: Request,
    response: Response,
    servicio: ServicioCerrarSesion = Depends(servicio_cerrar_sesion),
) -> CierreSesionSalida:
    revocadas = servicio.cerrar_actual(request.cookies.get(NOMBRE_COOKIE_REFRESH))
    response.delete_cookie(key=NOMBRE_COOKIE_REFRESH, path="/api/v1/auth")
    return CierreSesionSalida(mensaje="Sesión cerrada.", sesiones_revocadas=revocadas)


@router.delete("/sesiones", response_model=CierreSesionSalida)
def cerrar_todas_las_sesiones(
    response: Response,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioCerrarSesion = Depends(servicio_cerrar_sesion),
) -> CierreSesionSalida:
    revocadas = servicio.cerrar_todas(usuario.id)
    response.delete_cookie(key=NOMBRE_COOKIE_REFRESH, path="/api/v1/auth")
    return CierreSesionSalida(
        mensaje="Se cerraron todas tus sesiones activas.", sesiones_revocadas=revocadas
    )
