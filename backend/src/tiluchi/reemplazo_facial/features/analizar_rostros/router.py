from fastapi import APIRouter, Depends

from tiluchi.reemplazo_facial.contenedor import servicio_analizar_rostros
from tiluchi.reemplazo_facial.features.analizar_rostros.schemas import (
    AnalizarRostrosEntrada,
    ProcesoAnalisisRostrosSalida,
)
from tiluchi.reemplazo_facial.features.analizar_rostros.service import (
    ServicioAnalizarRostros,
)
from tiluchi.shared.presentation.dependencias import (
    UsuarioAutenticado,
    obtener_usuario_actual,
)

router = APIRouter(tags=["Reemplazo Facial"])


@router.post(
    "/proyectos/{proyecto_id}/rostros/analisis",
    response_model=ProcesoAnalisisRostrosSalida,
    status_code=201,
)
def analizar_rostros_video(
    proyecto_id: str,
    datos: AnalizarRostrosEntrada,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioAnalizarRostros = Depends(servicio_analizar_rostros),
) -> ProcesoAnalisisRostrosSalida:
    p = servicio.ejecutar(
        proyecto_id=proyecto_id,
        usuario_id=usuario.id,
        video_activo_id=datos.video_activo_id,
        intervalo_segundos=datos.intervalo_segundos,
        max_rostros=datos.max_rostros,
    )
    return ProcesoAnalisisRostrosSalida(
        proceso_id=p.id,
        proyecto_id=p.proyecto_id,
        tipo=p.tipo.value,
        estado=p.estado.value,
        creado_en=p.creado_en,
    )
