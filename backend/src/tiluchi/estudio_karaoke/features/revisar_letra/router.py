from fastapi import APIRouter, Depends

from tiluchi.estudio_karaoke.contenedor import servicio_revisar_letra
from tiluchi.estudio_karaoke.features.revisar_letra.schemas import (
    RevisarLetraEntrada,
    RevisarLetraSalida,
)
from tiluchi.estudio_karaoke.features.revisar_letra.service import ServicioRevisarLetra
from tiluchi.shared.presentation.dependencias import (
    UsuarioAutenticado,
    obtener_usuario_actual,
)

router = APIRouter(tags=["Estudio Karaoke"])


@router.patch(
    "/proyectos/{proyecto_id}/karaoke/{proceso_id}/letra",
    response_model=RevisarLetraSalida,
)
def revisar_letra_karaoke(
    proyecto_id: str,
    proceso_id: str,
    datos: RevisarLetraEntrada,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioRevisarLetra = Depends(servicio_revisar_letra),
) -> RevisarLetraSalida:
    res = servicio.ejecutar(
        proyecto_id=proyecto_id,
        proceso_id=proceso_id,
        usuario_id=usuario.id,
        segmentos_editados=(
            [s.model_dump() for s in datos.segmentos] if datos.segmentos is not None else None
        ),
        letra_manual=datos.letra_manual,
        aprobar_y_continuar=datos.aprobar_y_continuar,
    )
    mensaje = (
        "Letra aprobada; continuando con el renderizado del video karaoke."
        if datos.aprobar_y_continuar
        else "Cambios de letra guardados."
    )
    return RevisarLetraSalida(
        proceso_id=res.proceso_id,
        estado=res.estado,
        cantidad_segmentos=len(res.segmentos),
        segmentos=res.segmentos,
        mensaje=mensaje,
    )
