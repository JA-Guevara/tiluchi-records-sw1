from fastapi import APIRouter, Depends, Query

from tiluchi.administracion.contenedor import servicio_gestionar_usuarios
from tiluchi.administracion.features.gestionar_usuarios.schemas import (
    ActualizarEstadoUsuarioEntrada,
    ListaUsuariosAdminSalida,
    UsuarioAdminSalida,
)
from tiluchi.administracion.features.gestionar_usuarios.service import (
    ServicioGestionarUsuariosAdmin,
)
from tiluchi.shared.presentation.dependencias import UsuarioAutenticado, requerir_admin

router = APIRouter(prefix="/admin", tags=["Administración"])


def _a_salida(u: object) -> UsuarioAdminSalida:
    return UsuarioAdminSalida(
        id=getattr(u, "id"),
        correo=getattr(u, "correo"),
        nombre=getattr(u, "nombre"),
        rol=getattr(u, "rol").value,
        activo=getattr(u, "activo"),
        creado_en=getattr(u, "creado_en"),
    )


@router.get("/usuarios", response_model=ListaUsuariosAdminSalida)
def listar_usuarios_admin(
    q: str | None = Query(default=None, max_length=120),
    pagina: int = Query(default=1, ge=1),
    tamano: int = Query(default=20, ge=1, le=100),
    _admin: UsuarioAutenticado = Depends(requerir_admin),
    servicio: ServicioGestionarUsuariosAdmin = Depends(servicio_gestionar_usuarios),
) -> ListaUsuariosAdminSalida:
    res = servicio.listar(busqueda=q, pagina=pagina, tamano=tamano)
    return ListaUsuariosAdminSalida(
        items=[_a_salida(u) for u in res.items],
        total=res.total,
        pagina=res.pagina,
        tamano=res.tamano,
    )


@router.patch("/usuarios/{usuario_id}/estado", response_model=UsuarioAdminSalida)
def actualizar_estado_usuario_admin(
    usuario_id: str,
    datos: ActualizarEstadoUsuarioEntrada,
    admin: UsuarioAutenticado = Depends(requerir_admin),
    servicio: ServicioGestionarUsuariosAdmin = Depends(servicio_gestionar_usuarios),
) -> UsuarioAdminSalida:
    u = servicio.cambiar_estado(
        usuario_id=usuario_id, activo=datos.activo, actor_admin_id=admin.id
    )
    return _a_salida(u)
