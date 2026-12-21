from fastapi import APIRouter, Depends

from tiluchi.reemplazo_facial.contenedor import servicio_planificar_reemplazo
from tiluchi.reemplazo_facial.features.planificar_reemplazo.schemas import (
    PlanificarReemplazoEntrada,
    ProcesoReemplazoSalida,
)
from tiluchi.reemplazo_facial.features.planificar_reemplazo.service import (
    ServicioPlanificarReemplazo,
)
from tiluchi.shared.presentation.dependencias import (
    UsuarioAutenticado,
    obtener_usuario_actual,
)

router = APIRouter(tags=["Reemplazo Facial"])


@router.post(
    "/proyectos/{proyecto_id}/reemplazo-facial",
    response_model=ProcesoReemplazoSalida,
    status_code=201,
)
def planificar_reemplazo_facial(
    proyecto_id: str,
    datos: PlanificarReemplazoEntrada,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioPlanificarReemplazo = Depends(servicio_planificar_reemplazo),
) -> ProcesoReemplazoSalida:
    p = servicio.ejecutar(
        proyecto_id=proyecto_id,
        usuario_id=usuario.id,
        entrada=datos.model_dump(),
    )
    return ProcesoReemplazoSalida(
        proceso_id=p.id,
        proyecto_id=p.proyecto_id,
        tipo=p.tipo.value,
        estado=p.estado.value,
        posicion_cola=p.posicion_cola,
        creado_en=p.creado_en,
    )
