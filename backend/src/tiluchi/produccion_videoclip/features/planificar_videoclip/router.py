from fastapi import APIRouter, Depends

from tiluchi.produccion_videoclip.contenedor import servicio_planificar_videoclip
from tiluchi.produccion_videoclip.features.planificar_videoclip.schemas import (
    AnalizarAudioEntrada,
    PlanificarVideoclipEntrada,
    ProcesoVideoclipSalida,
)
from tiluchi.produccion_videoclip.features.planificar_videoclip.service import (
    ServicioPlanificarVideoclip,
)
from tiluchi.shared.presentation.dependencias import (
    UsuarioAutenticado,
    obtener_usuario_actual,
)

router = APIRouter(tags=["Producción Videoclip"])


@router.post(
    "/proyectos/{proyecto_id}/videoclip/analizar-audio",
    response_model=ProcesoVideoclipSalida,
    status_code=201,
)
def analizar_audio_videoclip(
    proyecto_id: str,
    datos: AnalizarAudioEntrada,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioPlanificarVideoclip = Depends(servicio_planificar_videoclip),
) -> ProcesoVideoclipSalida:
    p = servicio.analizar_audio(
        proyecto_id=proyecto_id,
        usuario_id=usuario.id,
        audio_activo_id=datos.audio_activo_id,
    )
    return ProcesoVideoclipSalida(
        proceso_id=p.id,
        proyecto_id=p.proyecto_id,
        tipo=p.tipo.value,
        estado=p.estado.value,
        etapa_actual=p.etapa_actual,
        posicion_cola=p.posicion_cola,
        creado_en=p.creado_en,
    )


@router.post(
    "/proyectos/{proyecto_id}/videoclip",
    response_model=ProcesoVideoclipSalida,
    status_code=201,
)
def planificar_videoclip(
    proyecto_id: str,
    datos: PlanificarVideoclipEntrada,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioPlanificarVideoclip = Depends(servicio_planificar_videoclip),
) -> ProcesoVideoclipSalida:
    p = servicio.planificar_videoclip(
        proyecto_id=proyecto_id,
        usuario_id=usuario.id,
        entrada=datos.model_dump(),
    )
    return ProcesoVideoclipSalida(
        proceso_id=p.id,
        proyecto_id=p.proyecto_id,
        tipo=p.tipo.value,
        estado=p.estado.value,
        etapa_actual=p.etapa_actual,
        posicion_cola=p.posicion_cola,
        creado_en=p.creado_en,
    )
