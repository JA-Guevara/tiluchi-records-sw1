from fastapi import APIRouter, Depends, Response

from tiluchi.cuentas_acceso.contenedor import servicio_eliminar_cuenta
from tiluchi.cuentas_acceso.features.eliminar_cuenta.schemas import (
    EliminarCuentaEntrada,
    EliminarCuentaSalida,
)
from tiluchi.cuentas_acceso.features.eliminar_cuenta.service import ServicioEliminarCuenta
from tiluchi.shared.presentation.dependencias import (
    NOMBRE_COOKIE_REFRESH,
    UsuarioAutenticado,
    obtener_usuario_actual,
)

router = APIRouter(prefix="/usuarios", tags=["Cuentas y Acceso"])


@router.delete("/me", response_model=EliminarCuentaSalida)
def eliminar_mi_cuenta(
    datos: EliminarCuentaEntrada,
    response: Response,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioEliminarCuenta = Depends(servicio_eliminar_cuenta),
) -> EliminarCuentaSalida:
    servicio.ejecutar(
        usuario.id,
        contrasena_actual=datos.contrasena_actual,
        confirmar=datos.confirmar,
    )
    response.delete_cookie(key=NOMBRE_COOKIE_REFRESH, path="/api/v1/auth")
    return EliminarCuentaSalida(
        mensaje="Tu cuenta y todos tus datos fueron eliminados permanentemente."
    )
