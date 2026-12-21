from fastapi import APIRouter, Depends, Query

from tiluchi.administracion.contenedor import servicio_estado_sistema
from tiluchi.administracion.features.estado_sistema.schemas import (
    EstadoSistemaSalida,
    ListaProcesosAdminSalida,
    ProcesoAdminSalida,
)
from tiluchi.administracion.features.estado_sistema.service import ServicioEstadoSistema
from tiluchi.shared.presentation.dependencias import UsuarioAutenticado, requerir_admin

router = APIRouter(prefix="/admin", tags=["Administración"])


@router.get("/sistema/estado", response_model=EstadoSistemaSalida)
def obtener_estado_sistema(
    _admin: UsuarioAutenticado = Depends(requerir_admin),
    servicio: ServicioEstadoSistema = Depends(servicio_estado_sistema),
) -> EstadoSistemaSalida:
    res = servicio.obtener_estado()
    return EstadoSistemaSalida(
        servidor_modelos=res.servidor_modelos,
        modelos=res.modelos,
        ollama=res.ollama,
        cola=res.cola,
    )


@router.get("/procesos", response_model=ListaProcesosAdminSalida)
def listar_procesos_admin(
    estado: str | None = Query(default=None),
    pagina: int = Query(default=1, ge=1),
    tamano: int = Query(default=20, ge=1, le=100),
    _admin: UsuarioAutenticado = Depends(requerir_admin),
    servicio: ServicioEstadoSistema = Depends(servicio_estado_sistema),
) -> ListaProcesosAdminSalida:
    res = servicio.listar_procesos(estado=estado, pagina=pagina, tamano=tamano)
    return ListaProcesosAdminSalida(
        items=[
            ProcesoAdminSalida(
                id=p.id,
                proyecto_id=p.proyecto_id,
                usuario_id=p.usuario_id,
                tipo=p.tipo.value,
                estado=p.estado.value,
                progreso=p.progreso,
                etapa_actual=p.etapa_actual,
                mensaje_error=p.mensaje_error,
                creado_en=p.creado_en,
                actualizado_en=p.actualizado_en,
            )
            for p in res.items
        ],
        total=res.total,
        pagina=res.pagina,
        tamano=res.tamano,
    )
