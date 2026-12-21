from fastapi import APIRouter, Depends

from tiluchi.estudio_karaoke.contenedor import servicio_planificar_karaoke
from tiluchi.estudio_karaoke.features.planificar_karaoke.schemas import (
    PlanificarKaraokeEntrada,
    PlanificarSeparacionEntrada,
    ProcesoKaraokeSalida,
)
from tiluchi.estudio_karaoke.features.planificar_karaoke.service import (
    ServicioPlanificarKaraoke,
)
from tiluchi.shared.presentation.dependencias import (
    UsuarioAutenticado,
    obtener_usuario_actual,
)

router = APIRouter(tags=["Estudio Karaoke"])


@router.post(
    "/proyectos/{proyecto_id}/karaoke/separar",
    response_model=ProcesoKaraokeSalida,
    status_code=201,
)
def planificar_separacion(
    proyecto_id: str,
    datos: PlanificarSeparacionEntrada,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioPlanificarKaraoke = Depends(servicio_planificar_karaoke),
) -> ProcesoKaraokeSalida:
    p = servicio.planificar_separacion(
        proyecto_id=proyecto_id,
        usuario_id=usuario.id,
        audio_activo_id=datos.audio_activo_id,
        calidad_separacion=datos.calidad_separacion,
    )
    return ProcesoKaraokeSalida(
        proceso_id=p.id,
        proyecto_id=p.proyecto_id,
        tipo=p.tipo.value,
        estado=p.estado.value,
        etapa_actual=p.etapa_actual,
        posicion_cola=p.posicion_cola,
        creado_en=p.creado_en,
    )


@router.post(
    "/proyectos/{proyecto_id}/karaoke",
    response_model=ProcesoKaraokeSalida,
    status_code=201,
)
def planificar_karaoke(
    proyecto_id: str,
    datos: PlanificarKaraokeEntrada,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioPlanificarKaraoke = Depends(servicio_planificar_karaoke),
) -> ProcesoKaraokeSalida:
    p = servicio.planificar_karaoke(
        proyecto_id=proyecto_id,
        usuario_id=usuario.id,
        entrada=datos.model_dump(),
    )
    return ProcesoKaraokeSalida(
        proceso_id=p.id,
        proyecto_id=p.proyecto_id,
        tipo=p.tipo.value,
        estado=p.estado.value,
        etapa_actual=p.etapa_actual,
        posicion_cola=p.posicion_cola,
        creado_en=p.creado_en,
    )
