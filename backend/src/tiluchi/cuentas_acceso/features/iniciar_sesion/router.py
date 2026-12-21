from fastapi import APIRouter, Depends, Request, Response

from tiluchi.cuentas_acceso.contenedor import (
    cookie_segura,
    dias_refresh,
    servicio_iniciar_sesion,
)
from tiluchi.cuentas_acceso.features.iniciar_sesion.schemas import (
    InicioSesionEntrada,
    InicioSesionSalida,
    UsuarioSesionSalida,
)
from tiluchi.cuentas_acceso.features.iniciar_sesion.service import ServicioIniciarSesion
from tiluchi.shared.presentation.dependencias import NOMBRE_COOKIE_REFRESH

router = APIRouter(prefix="/auth", tags=["Cuentas y Acceso"])


@router.post("/sesion", response_model=InicioSesionSalida)
def iniciar_sesion(
    datos: InicioSesionEntrada,
    request: Request,
    response: Response,
    servicio: ServicioIniciarSesion = Depends(servicio_iniciar_sesion),
) -> InicioSesionSalida:
    res = servicio.ejecutar(
        correo=datos.correo,
        contrasena=datos.contrasena,
        ip=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    response.set_cookie(
        key=NOMBRE_COOKIE_REFRESH,
        value=res.refresh_token,
        httponly=True,
        secure=cookie_segura(),
        samesite="lax",
        max_age=dias_refresh() * 86400,
        path="/api/v1/auth",
    )
    return InicioSesionSalida(
        access_token=res.access_token,
        usuario=UsuarioSesionSalida(
            id=res.usuario.id,
            correo=res.usuario.correo,
            nombre=res.usuario.nombre,
            telefono=res.usuario.telefono,
            rol=res.usuario.rol.value,
        ),
    )
