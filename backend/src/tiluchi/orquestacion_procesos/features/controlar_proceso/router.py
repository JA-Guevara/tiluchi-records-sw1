from fastapi import APIRouter, Depends

from tiluchi.orquestacion_procesos.contenedor import servicio_controlar_proceso
from tiluchi.orquestacion_procesos.features.controlar_proceso.schemas import (
    AprobarRevisionEntrada,
    ControlProcesoSalida,
)
from tiluchi.orquestacion_procesos.features.controlar_proceso.service import (
    ServicioControlarProceso,
)
from tiluchi.shared.presentation.dependencias import (
    UsuarioAutenticado,
    obtener_usuario_actual,
)

router = APIRouter(tags=["Procesos"])


@router.post("/procesos/{proceso_id}/cancelar", response_model=ControlProcesoSalida)
def cancelar_proceso(
    proceso_id: str,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioControlarProceso = Depends(servicio_controlar_proceso),
) -> ControlProcesoSalida:
    p = servicio.cancelar(proceso_id, usuario.id)
    return ControlProcesoSalida(
        id=p.id, estado=p.estado.value, progreso=p.progreso, mensaje="Proceso cancelado."
    )


@router.post("/procesos/{proceso_id}/reintentar", response_model=ControlProcesoSalida)
def reintentar_proceso(
    proceso_id: str,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioControlarProceso = Depends(servicio_controlar_proceso),
) -> ControlProcesoSalida:
    p = servicio.reintentar(proceso_id, usuario.id)
    return ControlProcesoSalida(
        id=p.id,
        estado=p.estado.value,
        progreso=p.progreso,
        mensaje="Proceso encolado nuevamente para reintento.",
    )


@router.post("/procesos/{proceso_id}/aprobar", response_model=ControlProcesoSalida)
def aprobar_revision_proceso(
    proceso_id: str,
    datos: AprobarRevisionEntrada | None = None,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioControlarProceso = Depends(servicio_controlar_proceso),
) -> ControlProcesoSalida:
    p = servicio.aprobar_y_reanudar(
        proceso_id,
        usuario.id,
        datos_usuario=datos.datos if datos else None,
    )
    return ControlProcesoSalida(
        id=p.id,
        estado=p.estado.value,
        progreso=p.progreso,
        mensaje="Revisión aprobada; el proceso continuará en segundo plano.",
    )
