from fastapi import APIRouter, Depends

from tiluchi.cuentas_acceso.contenedor import servicio_gestionar_perfil
from tiluchi.cuentas_acceso.features.gestionar_perfil.schemas import (
    ActualizarPerfilEntrada,
    CambiarPasswordEntrada,
    MensajeSalida,
    PerfilSalida,
)
from tiluchi.cuentas_acceso.features.gestionar_perfil.service import (
    ServicioGestionarPerfil,
)
from tiluchi.shared.presentation.dependencias import (
    UsuarioAutenticado,
    obtener_usuario_actual,
)

router = APIRouter(prefix="/usuarios", tags=["Cuentas y Acceso"])


@router.get("/me", response_model=PerfilSalida)
def obtener_mi_perfil(
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioGestionarPerfil = Depends(servicio_gestionar_perfil),
) -> PerfilSalida:
    entidad = servicio.obtener(usuario.id)
    return PerfilSalida(
        id=entidad.id,
        correo=entidad.correo,
        nombre=entidad.nombre,
        telefono=entidad.telefono,
        rol=entidad.rol.value,
        activo=entidad.activo,
        creado_en=entidad.creado_en,
    )


@router.patch("/me", response_model=PerfilSalida)
def actualizar_mi_perfil(
    datos: ActualizarPerfilEntrada,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioGestionarPerfil = Depends(servicio_gestionar_perfil),
) -> PerfilSalida:
    entidad = servicio.actualizar(
        usuario.id,
        nombre=datos.nombre,
        telefono=datos.telefono,
    )
    return PerfilSalida(
        id=entidad.id,
        correo=entidad.correo,
        nombre=entidad.nombre,
        telefono=entidad.telefono,
        rol=entidad.rol.value,
        activo=entidad.activo,
        creado_en=entidad.creado_en,
    )


@router.patch("/me/password", response_model=MensajeSalida)
def cambiar_mi_password(
    datos: CambiarPasswordEntrada,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioGestionarPerfil = Depends(servicio_gestionar_perfil),
) -> MensajeSalida:
    servicio.cambiar_contrasena(
        usuario.id,
        contrasena_actual=datos.contrasena_actual,
        nueva_contrasena=datos.nueva_contrasena,
    )
    return MensajeSalida(mensaje="Contraseña actualizada correctamente.")
