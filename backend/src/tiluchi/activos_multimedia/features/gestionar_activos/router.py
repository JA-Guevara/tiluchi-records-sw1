from fastapi import APIRouter, Depends, Query

from tiluchi.activos_multimedia.contenedor import servicio_gestionar_activos
from tiluchi.activos_multimedia.features.gestionar_activos.schemas import (
    ActivoItemSalida,
    EliminarActivoSalida,
    UrlTemporalSalida,
)
from tiluchi.activos_multimedia.features.gestionar_activos.service import (
    ServicioGestionarActivos,
)
from tiluchi.shared.presentation.dependencias import (
    UsuarioAutenticado,
    obtener_usuario_actual,
)

router = APIRouter(tags=["Activos Multimedia"])


def _a_salida(a: object) -> ActivoItemSalida:
    return ActivoItemSalida(
        id=getattr(a, "id"),
        proyecto_id=getattr(a, "proyecto_id"),
        tipo=getattr(a, "tipo").value,
        origen=getattr(a, "origen").value,
        estado=getattr(a, "estado").value,
        nombre_archivo=getattr(a, "nombre_archivo"),
        tipo_mime=getattr(a, "tipo_mime"),
        tamano_bytes=getattr(a, "tamano_bytes"),
        duracion_segundos=getattr(a, "duracion_segundos"),
        metadatos=getattr(a, "metadatos"),
        creado_en=getattr(a, "creado_en"),
    )


@router.get("/proyectos/{proyecto_id}/activos", response_model=list[ActivoItemSalida])
def listar_activos_proyecto(
    proyecto_id: str,
    origen: str | None = Query(default=None),
    tipo: str | None = Query(default=None),
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioGestionarActivos = Depends(servicio_gestionar_activos),
) -> list[ActivoItemSalida]:
    activos = servicio.listar_de_proyecto(
        proyecto_id, usuario.id, origen=origen, tipo=tipo
    )
    return [_a_salida(a) for a in activos]


@router.get("/activos/{activo_id}/descarga", response_model=UrlTemporalSalida)
def obtener_url_descarga(
    activo_id: str,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioGestionarActivos = Depends(servicio_gestionar_activos),
) -> UrlTemporalSalida:
    res = servicio.obtener_url(activo_id, usuario.id, disposicion="attachment")
    return UrlTemporalSalida(
        activo_id=res.activo.id,
        url=res.url,
        nombre_archivo=res.activo.nombre_archivo,
        tipo_mime=res.activo.tipo_mime,
        disposicion=res.disposicion,
    )


@router.get("/activos/{activo_id}/vista", response_model=UrlTemporalSalida)
def obtener_url_vista(
    activo_id: str,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioGestionarActivos = Depends(servicio_gestionar_activos),
) -> UrlTemporalSalida:
    res = servicio.obtener_url(activo_id, usuario.id, disposicion="inline")
    return UrlTemporalSalida(
        activo_id=res.activo.id,
        url=res.url,
        nombre_archivo=res.activo.nombre_archivo,
        tipo_mime=res.activo.tipo_mime,
        disposicion=res.disposicion,
    )


@router.delete("/activos/{activo_id}", response_model=EliminarActivoSalida)
def eliminar_activo(
    activo_id: str,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioGestionarActivos = Depends(servicio_gestionar_activos),
) -> EliminarActivoSalida:
    servicio.eliminar(activo_id, usuario.id)
    return EliminarActivoSalida(mensaje="Archivo eliminado correctamente.")
