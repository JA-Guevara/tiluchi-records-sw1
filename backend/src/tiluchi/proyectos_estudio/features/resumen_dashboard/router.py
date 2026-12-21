from fastapi import APIRouter, Depends

from tiluchi.proyectos_estudio.contenedor import servicio_resumen_dashboard
from tiluchi.proyectos_estudio.features.resumen_dashboard.schemas import (
    ProyectoResumenSalida,
    ResumenDashboardSalida,
)
from tiluchi.proyectos_estudio.features.resumen_dashboard.service import (
    ServicioResumenDashboard,
)
from tiluchi.shared.presentation.dependencias import (
    UsuarioAutenticado,
    obtener_usuario_actual,
)

router = APIRouter(prefix="/panel", tags=["Proyectos"])


@router.get("/resumen", response_model=ResumenDashboardSalida)
def obtener_resumen_dashboard(
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    servicio: ServicioResumenDashboard = Depends(servicio_resumen_dashboard),
) -> ResumenDashboardSalida:
    res = servicio.ejecutar(usuario.id)
    return ResumenDashboardSalida(
        total_proyectos=res.total_proyectos,
        total_activos=res.total_activos,
        procesos_activos=res.procesos_activos,
        procesos_completados=res.procesos_completados,
        proyectos_recientes=[
            ProyectoResumenSalida(
                id=item.proyecto.id,
                titulo=item.proyecto.titulo,
                descripcion=item.proyecto.descripcion,
                portada_activo_id=item.proyecto.portada_activo_id,
                actualizado_en=item.proyecto.actualizado_en,
                total_activos=item.total_activos,
                procesos_activos=item.procesos_activos,
            )
            for item in res.proyectos_recientes
        ],
        resultados_recientes=res.resultados_recientes,
        procesos_recientes=res.procesos_recientes,
    )
