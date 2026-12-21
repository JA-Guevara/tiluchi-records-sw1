from fastapi import APIRouter, Depends

from tiluchi.activos_multimedia.contenedor import servicio_subir_activo
from tiluchi.activos_multimedia.features.subir_activo.schemas import (
    ActivoSalida,
    ConfirmarSubidaEntrada,
    SolicitarSubidaEntrada,
    SolicitarSubidaSalida,
)
from tiluchi.activos_multimedia.features.subir_activo.service import ServicioSubirActivo
from tiluchi.shared.presentation.dependencias import (
    UsuarioAutenticado,
    obtener_usuario_actual,
)

router = APIRouter(tags=["Activos Multimedia"])


@router.post(
    "/proyectos/{proyecto_id}/activos/subidas",
    response_model=SolicitarSubidaSalida,
    status_code=201,
)
def solicitar_subida_activo(
    proyecto_id: str,
    datos: SolicitarSubidaEntrada,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioSubirActivo = Depends(servicio_subir_activo),
) -> SolicitarSubidaSalida:
    res = servicio.solicitar(
        proyecto_id=proyecto_id,
        usuario_id=usuario.id,
        tipo=datos.tipo,
        nombre_archivo=datos.nombre_archivo,
        tipo_mime=datos.tipo_mime,
        tamano_estimado_bytes=datos.tamano_estimado_bytes,
        duracion_segundos=datos.duracion_segundos,
    )
    return SolicitarSubidaSalida(
        activo_id=res.activo.id,
        url_subida=res.url_subida,
        clave_objeto=res.activo.clave_objeto,
        tamano_max_bytes=res.tamano_max_bytes,
        expira_segundos=res.expira_segundos,
    )


@router.post("/activos/{activo_id}/confirmar", response_model=ActivoSalida)
def confirmar_subida_activo(
    activo_id: str,
    datos: ConfirmarSubidaEntrada | None = None,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioSubirActivo = Depends(servicio_subir_activo),
) -> ActivoSalida:
    activo = servicio.confirmar(
        activo_id=activo_id,
        usuario_id=usuario.id,
        duracion_segundos=datos.duracion_segundos if datos else None,
        metadatos=datos.metadatos if datos else None,
    )
    return ActivoSalida(
        id=activo.id,
        proyecto_id=activo.proyecto_id,
        tipo=activo.tipo.value,
        origen=activo.origen.value,
        estado=activo.estado.value,
        nombre_archivo=activo.nombre_archivo,
        tipo_mime=activo.tipo_mime,
        tamano_bytes=activo.tamano_bytes,
        duracion_segundos=activo.duracion_segundos,
        metadatos=activo.metadatos,
        creado_en=activo.creado_en,
    )
