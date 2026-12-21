from fastapi import APIRouter, Depends

from tiluchi.estudio_karaoke.contenedor import servicio_generar_mezcla
from tiluchi.estudio_karaoke.features.generar_mezcla.schemas import (
    GenerarMezclaEntrada,
    MezclaProcesoSalida,
)
from tiluchi.estudio_karaoke.features.generar_mezcla.service import ServicioGenerarMezcla
from tiluchi.shared.presentation.dependencias import (
    UsuarioAutenticado,
    obtener_usuario_actual,
)

router = APIRouter(tags=["Estudio Karaoke"])


@router.post(
    "/proyectos/{proyecto_id}/karaoke/mezcla",
    response_model=MezclaProcesoSalida,
    status_code=201,
)
def generar_mezcla_karaoke(
    proyecto_id: str,
    datos: GenerarMezclaEntrada,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioGenerarMezcla = Depends(servicio_generar_mezcla),
) -> MezclaProcesoSalida:
    p = servicio.ejecutar(
        proyecto_id=proyecto_id,
        usuario_id=usuario.id,
        instrumental_activo_id=datos.instrumental_activo_id,
        toma_activo_id=datos.toma_activo_id,
        volumen_voz=datos.volumen_voz,
        volumen_pista=datos.volumen_pista,
        desfase_ms=datos.desfase_ms,
    )
    return MezclaProcesoSalida(
        proceso_id=p.id,
        proyecto_id=p.proyecto_id,
        tipo=p.tipo.value,
        estado=p.estado.value,
        creado_en=p.creado_en,
    )
