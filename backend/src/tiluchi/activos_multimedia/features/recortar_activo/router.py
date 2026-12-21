from fastapi import APIRouter, Depends

from tiluchi.activos_multimedia.contenedor import servicio_recortar_activo
from tiluchi.activos_multimedia.features.recortar_activo.schemas import (
    RecortarActivoEntrada,
    RecortarActivoSalida,
)
from tiluchi.activos_multimedia.features.recortar_activo.service import (
    ServicioRecortarActivo,
)
from tiluchi.shared.presentation.dependencias import (
    UsuarioAutenticado,
    obtener_usuario_actual,
)

router = APIRouter(tags=["Activos Multimedia"])


@router.post("/activos/{activo_id}/recortar", response_model=RecortarActivoSalida, status_code=201)
def recortar_activo(
    activo_id: str,
    datos: RecortarActivoEntrada,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioRecortarActivo = Depends(servicio_recortar_activo),
) -> RecortarActivoSalida:
    nuevo = servicio.ejecutar(
        activo_id=activo_id,
        usuario_id=usuario.id,
        inicio_segundos=datos.inicio_segundos,
        fin_segundos=datos.fin_segundos,
        nombre_salida=datos.nombre_salida,
    )
    return RecortarActivoSalida(
        id=nuevo.id,
        proyecto_id=nuevo.proyecto_id,
        tipo=nuevo.tipo.value,
        nombre_archivo=nuevo.nombre_archivo,
        tamano_bytes=nuevo.tamano_bytes or 0,
        duracion_segundos=nuevo.duracion_segundos or 0.0,
        creado_en=nuevo.creado_en,
    )
