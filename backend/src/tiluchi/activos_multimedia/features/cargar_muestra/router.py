from fastapi import APIRouter, Depends

from tiluchi.activos_multimedia.contenedor import servicio_cargar_muestra
from tiluchi.activos_multimedia.features.cargar_muestra.schemas import MuestraCargadaSalida
from tiluchi.activos_multimedia.features.cargar_muestra.service import ServicioCargarMuestra
from tiluchi.shared.presentation.dependencias import (
    UsuarioAutenticado,
    obtener_usuario_actual,
)

router = APIRouter(tags=["Activos Multimedia"])


@router.post(
    "/proyectos/{proyecto_id}/activos/muestra",
    response_model=MuestraCargadaSalida,
    status_code=201,
)
def cargar_muestra_proyecto(
    proyecto_id: str,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioCargarMuestra = Depends(servicio_cargar_muestra),
) -> MuestraCargadaSalida:
    activo = servicio.ejecutar(proyecto_id=proyecto_id, usuario_id=usuario.id)
    return MuestraCargadaSalida(
        id=activo.id,
        proyecto_id=activo.proyecto_id,
        tipo=activo.tipo.value,
        origen=activo.origen.value,
        estado=activo.estado.value,
        nombre_archivo=activo.nombre_archivo,
        tipo_mime=activo.tipo_mime,
        tamano_bytes=activo.tamano_bytes or 0,
        duracion_segundos=activo.duracion_segundos or 12.0,
        metadatos=activo.metadatos,
        creado_en=activo.creado_en,
    )
