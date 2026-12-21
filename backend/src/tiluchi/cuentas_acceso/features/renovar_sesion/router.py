from fastapi import APIRouter, Depends, Request, Response

from tiluchi.cuentas_acceso.contenedor import (
    cookie_segura,
    dias_refresh,
    servicio_renovar_sesion,
)
from tiluchi.cuentas_acceso.features.renovar_sesion.schemas import RenovarSesionSalida
from tiluchi.cuentas_acceso.features.renovar_sesion.service import ServicioRenovarSesion
from tiluchi.shared.presentation.dependencias import NOMBRE_COOKIE_REFRESH

router = APIRouter(prefix="/auth", tags=["Cuentas y Acceso"])


@router.post("/renovar", response_model=RenovarSesionSalida)
def renovar_sesion(
    request: Request,
    response: Response,
    servicio: ServicioRenovarSesion = Depends(servicio_renovar_sesion),
) -> RenovarSesionSalida:
    res = servicio.ejecutar(
        refresh_token=request.cookies.get(NOMBRE_COOKIE_REFRESH),
        ip=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    response.set_cookie(
        key=NOMBRE_COOKIE_REFRESH,
        value=res.nuevo_refresh_token,
        httponly=True,
        secure=cookie_segura(),
        samesite="lax",
        max_age=dias_refresh() * 86400,
        path="/api/v1/auth",
    )
    return RenovarSesionSalida(access_token=res.access_token)
