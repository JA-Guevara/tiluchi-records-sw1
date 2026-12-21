from fastapi import APIRouter, Depends, Request

from tiluchi.cuentas_acceso.contenedor import servicio_recuperar_password
from tiluchi.cuentas_acceso.features.recuperar_password.schemas import (
    RestablecerContrasenaEntrada,
    RestablecerContrasenaSalida,
    SolicitarRecuperacionEntrada,
    SolicitarRecuperacionSalida,
)
from tiluchi.cuentas_acceso.features.recuperar_password.service import (
    ServicioRecuperarPassword,
)

router = APIRouter(prefix="/auth", tags=["Cuentas y Acceso"])


@router.post("/recuperar", response_model=SolicitarRecuperacionSalida)
def solicitar_recuperacion(
    datos: SolicitarRecuperacionEntrada,
    request: Request,
    servicio: ServicioRecuperarPassword = Depends(servicio_recuperar_password),
) -> SolicitarRecuperacionSalida:
    servicio.solicitar(
        correo=datos.correo,
        ip=request.client.host if request.client else None,
    )
    return SolicitarRecuperacionSalida(
        mensaje="Si el correo existe, enviamos instrucciones para restablecer la contraseña."
    )


@router.post("/restablecer", response_model=RestablecerContrasenaSalida)
def restablecer_contrasena(
    datos: RestablecerContrasenaEntrada,
    servicio: ServicioRecuperarPassword = Depends(servicio_recuperar_password),
) -> RestablecerContrasenaSalida:
    servicio.restablecer(
        token=datos.token,
        nueva_contrasena=datos.nueva_contrasena,
    )
    return RestablecerContrasenaSalida(
        mensaje="Contraseña actualizada. Inicia sesión nuevamente."
    )
