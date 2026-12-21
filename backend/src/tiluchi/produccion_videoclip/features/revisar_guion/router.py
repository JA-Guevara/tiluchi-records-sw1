from fastapi import APIRouter, Depends

from tiluchi.produccion_videoclip.contenedor import servicio_revisar_guion
from tiluchi.produccion_videoclip.features.revisar_guion.schemas import (
    RevisarGuionEntrada,
    RevisarGuionSalida,
)
from tiluchi.produccion_videoclip.features.revisar_guion.service import ServicioRevisarGuion
from tiluchi.shared.presentation.dependencias import (
    UsuarioAutenticado,
    obtener_usuario_actual,
)

router = APIRouter(tags=["Producción Videoclip"])


@router.patch(
    "/proyectos/{proyecto_id}/videoclip/{proceso_id}/guion",
    response_model=RevisarGuionSalida,
)
def revisar_guion_videoclip(
    proyecto_id: str,
    proceso_id: str,
    datos: RevisarGuionEntrada,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioRevisarGuion = Depends(servicio_revisar_guion),
) -> RevisarGuionSalida:
    res = servicio.ejecutar(
        proyecto_id=proyecto_id,
        proceso_id=proceso_id,
        usuario_id=usuario.id,
        escenas_raw=[e.model_dump() for e in datos.escenas],
        aprobar_y_continuar=datos.aprobar_y_continuar,
    )
    mensaje = (
        "Guion aprobado; continuando producción del videoclip."
        if datos.aprobar_y_continuar
        else "Cambios en el guion guardados."
    )
    return RevisarGuionSalida(
        proceso_id=res.proceso_id,
        estado=res.estado,
        cantidad_escenas=len(res.escenas),
        escenas=res.escenas,
        mensaje=mensaje,
    )
