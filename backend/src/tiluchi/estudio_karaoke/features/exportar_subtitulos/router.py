from fastapi import APIRouter, Depends, Query

from tiluchi.estudio_karaoke.contenedor import servicio_exportar_subtitulos
from tiluchi.estudio_karaoke.features.exportar_subtitulos.schemas import (
    ExportarSubtitulosSalida,
    FormatoSubtitulo,
)
from tiluchi.estudio_karaoke.features.exportar_subtitulos.service import (
    ServicioExportarSubtitulos,
)
from tiluchi.shared.presentation.dependencias import (
    UsuarioAutenticado,
    obtener_usuario_actual,
)

router = APIRouter(tags=["Estudio Karaoke"])


@router.get(
    "/proyectos/{proyecto_id}/karaoke/{proceso_id}/subtitulos",
    response_model=ExportarSubtitulosSalida,
)
def exportar_subtitulos_karaoke(
    proyecto_id: str,
    proceso_id: str,
    formato: FormatoSubtitulo = Query(default="lrc"),
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioExportarSubtitulos = Depends(servicio_exportar_subtitulos),
) -> ExportarSubtitulosSalida:
    res = servicio.ejecutar(
        proyecto_id=proyecto_id,
        proceso_id=proceso_id,
        usuario_id=usuario.id,
        formato=formato,
    )
    return ExportarSubtitulosSalida(
        proceso_id=res.proceso_id,
        formato=formato,
        nombre_archivo=res.nombre_archivo,
        contenido=res.contenido,
    )
