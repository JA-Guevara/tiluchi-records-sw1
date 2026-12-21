from fastapi import APIRouter, Depends, Query

from tiluchi.administracion.contenedor import servicio_consultar_auditoria
from tiluchi.administracion.features.consultar_auditoria.schemas import (
    ListaAuditoriaSalida,
    RegistroAuditoriaSalida,
)
from tiluchi.administracion.features.consultar_auditoria.service import (
    ServicioConsultarAuditoria,
)
from tiluchi.shared.presentation.dependencias import UsuarioAutenticado, requerir_admin

router = APIRouter(prefix="/admin", tags=["Administración"])


@router.get("/auditoria", response_model=ListaAuditoriaSalida)
def consultar_auditoria_admin(
    usuario_id: str | None = Query(default=None),
    evento: str | None = Query(default=None),
    pagina: int = Query(default=1, ge=1),
    tamano: int = Query(default=50, ge=1, le=100),
    _admin: UsuarioAutenticado = Depends(requerir_admin),
    servicio: ServicioConsultarAuditoria = Depends(servicio_consultar_auditoria),
) -> ListaAuditoriaSalida:
    res = servicio.listar(
        usuario_id=usuario_id, evento=evento, pagina=pagina, tamano=tamano
    )
    return ListaAuditoriaSalida(
        items=[
            RegistroAuditoriaSalida(
                id=r.id,
                evento=r.evento,
                usuario_id=r.usuario_id,
                recurso_tipo=r.recurso_tipo,
                recurso_id=r.recurso_id,
                datos=r.datos,
                creado_en=r.creado_en,
            )
            for r in res.items
        ],
        total=res.total,
        pagina=res.pagina,
        tamano=res.tamano,
    )
