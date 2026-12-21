from fastapi import APIRouter, Depends

from tiluchi.administracion.contenedor import servicio_gestionar_limites
from tiluchi.administracion.features.gestionar_limites.schemas import (
    ActualizarLimitesEntrada,
    LimitesUsuarioSalida,
)
from tiluchi.administracion.features.gestionar_limites.service import (
    ServicioGestionarLimites,
)
from tiluchi.shared.presentation.dependencias import UsuarioAutenticado, requerir_admin

router = APIRouter(prefix="/admin", tags=["Administración"])


@router.get("/limites/{usuario_id}", response_model=LimitesUsuarioSalida)
def obtener_limites_usuario(
    usuario_id: str,
    _admin: UsuarioAutenticado = Depends(requerir_admin),
    servicio: ServicioGestionarLimites = Depends(servicio_gestionar_limites),
) -> LimitesUsuarioSalida:
    lim = servicio.obtener(usuario_id)
    return LimitesUsuarioSalida(
        usuario_id=lim.usuario_id,
        max_tamano_mb=lim.max_tamano_mb,
        max_duracion_segundos=lim.max_duracion_segundos,
        max_procesos_simultaneos=lim.max_procesos_simultaneos,
        actualizado_en=lim.actualizado_en,
    )


@router.patch("/limites/{usuario_id}", response_model=LimitesUsuarioSalida)
def actualizar_limites_usuario(
    usuario_id: str,
    datos: ActualizarLimitesEntrada,
    admin: UsuarioAutenticado = Depends(requerir_admin),
    servicio: ServicioGestionarLimites = Depends(servicio_gestionar_limites),
) -> LimitesUsuarioSalida:
    lim = servicio.actualizar(
        usuario_id=usuario_id,
        max_tamano_mb=datos.max_tamano_mb,
        max_duracion_segundos=datos.max_duracion_segundos,
        max_procesos_simultaneos=datos.max_procesos_simultaneos,
        actor_admin_id=admin.id,
    )
    return LimitesUsuarioSalida(
        usuario_id=lim.usuario_id,
        max_tamano_mb=lim.max_tamano_mb,
        max_duracion_segundos=lim.max_duracion_segundos,
        max_procesos_simultaneos=lim.max_procesos_simultaneos,
        actualizado_en=lim.actualizado_en,
    )
