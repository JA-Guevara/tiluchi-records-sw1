from fastapi import APIRouter, Depends

from tiluchi.activos_multimedia.contenedor import servicio_importar_desde_enlace
from tiluchi.activos_multimedia.features.importar_desde_enlace.schemas import (
    ActivoImportadoSalida,
    ImportarEnlaceEntrada,
)
from tiluchi.activos_multimedia.features.importar_desde_enlace.service import (
    ServicioImportarDesdeEnlace,
)
from tiluchi.shared.presentation.dependencias import (
    UsuarioAutenticado,
    obtener_usuario_actual,
)

router = APIRouter(tags=["Activos Multimedia"])


@router.post(
    "/proyectos/{proyecto_id}/activos/importar-enlace",
    response_model=ActivoImportadoSalida,
    status_code=201,
)
def importar_activo_desde_enlace(
    proyecto_id: str,
    datos: ImportarEnlaceEntrada,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioImportarDesdeEnlace = Depends(servicio_importar_desde_enlace),
) -> ActivoImportadoSalida:
    activo = servicio.ejecutar(
        proyecto_id=proyecto_id,
        usuario_id=usuario.id,
        url=datos.url,
        modo=datos.modo,
        tipo=datos.tipo,
        nombre_opcional=datos.nombre_opcional,
    )
    return ActivoImportadoSalida(
        id=activo.id,
        proyecto_id=activo.proyecto_id,
        tipo=activo.tipo.value,
        origen=activo.origen.value,
        estado=activo.estado.value,
        nombre_archivo=activo.nombre_archivo,
        tipo_mime=activo.tipo_mime,
        tamano_bytes=activo.tamano_bytes or 0,
        duracion_segundos=activo.duracion_segundos,
        metadatos=activo.metadatos,
        creado_en=activo.creado_en,
    )
