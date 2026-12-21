from fastapi import APIRouter, Depends

from tiluchi.reemplazo_facial.contenedor import servicio_vista_previa
from tiluchi.reemplazo_facial.features.vista_previa.schemas import (
    ProcesoVistaPreviaSalida,
    VistaPreviaFacialEntrada,
)
from tiluchi.reemplazo_facial.features.vista_previa.service import (
    ServicioVistaPreviaFacial,
)
from tiluchi.shared.presentation.dependencias import (
    UsuarioAutenticado,
    obtener_usuario_actual,
)

router = APIRouter(tags=["Reemplazo Facial"])


@router.post(
    "/proyectos/{proyecto_id}/reemplazo-facial/vista-previa",
    response_model=ProcesoVistaPreviaSalida,
    status_code=201,
)
def crear_vista_previa_facial(
    proyecto_id: str,
    datos: VistaPreviaFacialEntrada,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioVistaPreviaFacial = Depends(servicio_vista_previa),
) -> ProcesoVistaPreviaSalida:
    p = servicio.ejecutar(
        proyecto_id=proyecto_id,
        usuario_id=usuario.id,
        entrada=datos.model_dump(),
    )
    return ProcesoVistaPreviaSalida(
        proceso_id=p.id,
        proyecto_id=p.proyecto_id,
        tipo=p.tipo.value,
        estado=p.estado.value,
        creado_en=p.creado_en,
    )
