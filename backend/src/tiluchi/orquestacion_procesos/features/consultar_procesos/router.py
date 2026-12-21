import asyncio
import json
from collections.abc import AsyncIterator

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse

from tiluchi.orquestacion_procesos.contenedor import servicio_consultar_procesos
from tiluchi.orquestacion_procesos.features.consultar_procesos.schemas import (
    EstadoColaSalida,
    EtapaDetalleSalida,
    ProcesoDetalleSalida,
)
from tiluchi.orquestacion_procesos.features.consultar_procesos.service import (
    DetalleProceso,
    ServicioConsultarProcesos,
)
from tiluchi.shared.presentation.dependencias import (
    UsuarioAutenticado,
    obtener_usuario_actual,
)
from tiluchi.shared.presentation.sse import formatear_evento_sse

router = APIRouter(tags=["Procesos"])


def _a_salida(det: DetalleProceso) -> ProcesoDetalleSalida:
    p = det.proceso
    return ProcesoDetalleSalida(
        id=p.id,
        proyecto_id=p.proyecto_id,
        tipo=p.tipo.value,
        estado=p.estado.value,
        progreso=p.progreso,
        paso_actual=p.paso_actual,
        etapa_actual=p.etapa_actual,
        requiere_gpu=p.requiere_gpu,
        posicion_cola=det.posicion_cola,
        tiempo_estimado_segundos=p.tiempo_estimado_segundos,
        entrada=p.entrada,
        estado_intermedio=p.estado_intermedio,
        resultado=p.resultado,
        mensaje_error=p.mensaje_error,
        codigo_error=p.codigo_error,
        intentos=p.intentos,
        etapas=[
            EtapaDetalleSalida(
                id=e.id,
                nombre=e.nombre,
                orden=e.orden,
                estado=e.estado.value,
                progreso=e.progreso,
                mensaje=e.mensaje,
                iniciada_en=e.iniciada_en,
                completada_en=e.completada_en,
            )
            for e in det.etapas
        ],
        iniciado_en=p.iniciado_en,
        completado_en=p.completado_en,
        creado_en=p.creado_en,
        actualizado_en=p.actualizado_en,
    )


@router.get("/proyectos/{proyecto_id}/procesos", response_model=list[ProcesoDetalleSalida])
def listar_procesos_proyecto(
    proyecto_id: str,
    estado: str | None = Query(default=None),
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioConsultarProcesos = Depends(servicio_consultar_procesos),
) -> list[ProcesoDetalleSalida]:
    return [_a_salida(d) for d in servicio.listar_de_proyecto(proyecto_id, usuario.id, estado=estado)]


@router.get("/procesos/{proceso_id}", response_model=ProcesoDetalleSalida)
def obtener_detalle_proceso(
    proceso_id: str,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioConsultarProcesos = Depends(servicio_consultar_procesos),
) -> ProcesoDetalleSalida:
    return _a_salida(servicio.obtener_detalle(proceso_id, usuario.id))


@router.get("/procesos/{proceso_id}/eventos")
async def stream_eventos_proceso(
    proceso_id: str,
    max_iteraciones: int = Query(default=120, ge=1, le=1200),
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioConsultarProcesos = Depends(servicio_consultar_procesos),
) -> StreamingResponse:
    # Verificación previa de existencia y permisos antes de abrir el stream
    servicio.obtener_detalle(proceso_id, usuario.id)

    async def generador() -> AsyncIterator[str]:
        ultimo_hash = ""
        for _ in range(max_iteraciones):
            carga, cerrar = servicio.instantanea_sse(proceso_id, usuario.id)
            firma = json.dumps(carga, sort_keys=True, default=str)
            if firma != ultimo_hash:
                ultimo_hash = firma
                yield formatear_evento_sse("progreso", carga)
            if cerrar:
                yield formatear_evento_sse("fin", carga)
                break
            await asyncio.sleep(0.4)

    return StreamingResponse(
        generador(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/cola/estado", response_model=EstadoColaSalida)
def obtener_estado_cola(
    _usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioConsultarProcesos = Depends(servicio_consultar_procesos),
) -> EstadoColaSalida:
    res = servicio.estado_cola()
    return EstadoColaSalida(
        pendientes=res.pendientes,
        gpu_ocupada=res.gpu_ocupada,
        ia_disponible=res.ia_disponible,
        detalle=res.detalle,
    )
