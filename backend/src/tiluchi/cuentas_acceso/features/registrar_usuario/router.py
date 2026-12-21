from fastapi import APIRouter, Depends, Request, Response

from tiluchi.cuentas_acceso.contenedor import (
    cookie_segura,
    dias_refresh,
    servicio_registrar_usuario,
)
from tiluchi.cuentas_acceso.features.registrar_usuario.schemas import (
    RegistroEntrada,
    RegistroSalida,
    UsuarioSalida,
)
from tiluchi.cuentas_acceso.features.registrar_usuario.service import (
    ServicioRegistrarUsuario,
)
from tiluchi.shared.presentation.dependencias import NOMBRE_COOKIE_REFRESH

router = APIRouter(prefix="/auth", tags=["Cuentas y Acceso"])


@router.post("/registro", response_model=RegistroSalida, status_code=201)
def registrar_usuario(
    datos: RegistroEntrada,
    request: Request,
    response: Response,
    servicio: ServicioRegistrarUsuario = Depends(servicio_registrar_usuario),
) -> RegistroSalida:
    res = servicio.ejecutar(
        correo=datos.correo,
        contrasena=datos.contrasena,
        nombre=datos.nombre,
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
    return RegistroSalida(
        access_token=res.access_token,
        usuario=UsuarioSalida(
            id=res.usuario.id,
            correo=res.usuario.correo,
            nombre=res.usuario.nombre,
            telefono=res.usuario.telefono,
            rol=res.usuario.rol.value,
        ),
    )
