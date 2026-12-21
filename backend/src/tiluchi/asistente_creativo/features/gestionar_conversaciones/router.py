from fastapi import APIRouter, Depends

from tiluchi.asistente_creativo.contenedor import servicio_gestionar_conversaciones
from tiluchi.asistente_creativo.features.gestionar_conversaciones.schemas import (
    ConversacionDetalleSalida,
    ConversacionResumenSalida,
    EliminarConversacionSalida,
    MensajeHistorialSalida,
)
from tiluchi.asistente_creativo.features.gestionar_conversaciones.service import (
    ServicioGestionarConversaciones,
)
from tiluchi.shared.presentation.dependencias import (
    UsuarioAutenticado,
    obtener_usuario_actual,
)

router = APIRouter(tags=["Asistente Creativo"])


@router.get(
    "/proyectos/{proyecto_id}/asistente/conversaciones",
    response_model=list[ConversacionResumenSalida],
)
def listar_conversaciones_proyecto(
    proyecto_id: str,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioGestionarConversaciones = Depends(servicio_gestionar_conversaciones),
) -> list[ConversacionResumenSalida]:
    convs = servicio.listar(usuario.id, proyecto_id=proyecto_id)
    return [
        ConversacionResumenSalida(
            id=c.id,
            proyecto_id=c.proyecto_id,
            titulo=c.titulo,
            creado_en=c.creado_en,
            actualizado_en=c.actualizado_en,
        )
        for c in convs
    ]


@router.get(
    "/asistente/conversaciones/{conversacion_id}",
    response_model=ConversacionDetalleSalida,
)
def obtener_conversacion(
    conversacion_id: str,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioGestionarConversaciones = Depends(servicio_gestionar_conversaciones),
) -> ConversacionDetalleSalida:
    c = servicio.obtener_detalle(conversacion_id, usuario.id)
    return ConversacionDetalleSalida(
        id=c.id,
        proyecto_id=c.proyecto_id,
        titulo=c.titulo,
        creado_en=c.creado_en,
        actualizado_en=c.actualizado_en,
        mensajes=[
            MensajeHistorialSalida(
                id=m.id,
                rol=m.rol,
                contenido=m.contenido,
                proveedor=m.proveedor,
                creado_en=m.creado_en,
            )
            for m in c.mensajes
        ],
    )


@router.delete(
    "/asistente/conversaciones/{conversacion_id}",
    response_model=EliminarConversacionSalida,
)
def eliminar_conversacion(
    conversacion_id: str,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioGestionarConversaciones = Depends(servicio_gestionar_conversaciones),
) -> EliminarConversacionSalida:
    servicio.eliminar(conversacion_id, usuario.id)
    return EliminarConversacionSalida(mensaje="Conversación eliminada.")
