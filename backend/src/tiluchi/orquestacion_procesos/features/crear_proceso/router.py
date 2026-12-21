from fastapi import APIRouter, Depends

from tiluchi.orquestacion_procesos.contenedor import servicio_crear_proceso
from tiluchi.orquestacion_procesos.features.crear_proceso.schemas import (
    CrearProcesoEntrada,
    EtapaSalida,
    ProcesoCreadoSalida,
)
from tiluchi.orquestacion_procesos.features.crear_proceso.service import ServicioCrearProceso
from tiluchi.shared.presentation.dependencias import (
    UsuarioAutenticado,
    obtener_usuario_actual,
)

router = APIRouter(tags=["Procesos"])


@router.post(
    "/proyectos/{proyecto_id}/procesos",
    response_model=ProcesoCreadoSalida,
    status_code=201,
)
def crear_proceso(
    proyecto_id: str,
    datos: CrearProcesoEntrada,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioCrearProceso = Depends(servicio_crear_proceso),
) -> ProcesoCreadoSalida:
    res = servicio.ejecutar(
        proyecto_id=proyecto_id,
        usuario_id=usuario.id,
        tipo=datos.tipo,
        entrada=datos.entrada,
    )
    return ProcesoCreadoSalida(
        id=res.proceso.id,
        proyecto_id=res.proceso.proyecto_id,
        tipo=res.proceso.tipo.value,
        estado=res.proceso.estado.value,
        progreso=res.proceso.progreso,
        etapa_actual=res.proceso.etapa_actual,
        posicion_cola=res.posicion_cola,
        tiempo_estimado_segundos=res.proceso.tiempo_estimado_segundos,
        etapas=[
            EtapaSalida(
                id=e.id,
                nombre=e.nombre,
                orden=e.orden,
                estado=e.estado.value,
                progreso=e.progreso,
                mensaje=e.mensaje,
            )
            for e in res.etapas
        ],
        creado_en=res.proceso.creado_en,
    )
