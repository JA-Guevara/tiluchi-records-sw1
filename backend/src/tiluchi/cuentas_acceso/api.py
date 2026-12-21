"""Fachada pública de cuentas_acceso (Regla 4: solo funciones y DTO simples)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from tiluchi.cuentas_acceso.contenedor import obtener_estado
from tiluchi.shared.domain.enums import UserRole
from tiluchi.shared.domain.errores import NotFoundError, UnauthorizedError
from tiluchi.shared.domain.eventos import EventoDominio


@dataclass(frozen=True)
class UsuarioDTO:
    id: str
    correo: str
    nombre: str | None
    telefono: str | None
    rol: UserRole
    activo: bool
    creado_en: datetime


def _a_dto(u: object) -> UsuarioDTO:
    return UsuarioDTO(
        id=getattr(u, "id"),
        correo=getattr(u, "correo"),
        nombre=getattr(u, "nombre"),
        telefono=getattr(u, "telefono"),
        rol=getattr(u, "rol"),
        activo=getattr(u, "activo"),
        creado_en=getattr(u, "creado_en"),
    )


def validar_token_acceso(token: str) -> UsuarioDTO:
    estado = obtener_estado()
    datos = estado.tokens.decodificar_acceso(token)
    usuario_id = str(datos.get("sub", ""))
    if not usuario_id:
        raise UnauthorizedError("Token de acceso inválido.", code="TOKEN_INVALID")
    usuario = estado.usuarios.buscar_por_id(usuario_id)
    if usuario is None:
        raise UnauthorizedError("El usuario ya no existe.", code="USER_NOT_FOUND")
    return _a_dto(usuario)


def obtener_usuario(usuario_id: str) -> UsuarioDTO | None:
    estado = obtener_estado()
    usuario = estado.usuarios.buscar_por_id(usuario_id)
    return _a_dto(usuario) if usuario else None


def listar_usuarios(
    *, busqueda: str | None = None, offset: int = 0, limite: int = 50
) -> tuple[list[UsuarioDTO], int]:
    estado = obtener_estado()
    usuarios, total = estado.usuarios.listar(busqueda=busqueda, offset=offset, limite=limite)
    return [_a_dto(u) for u in usuarios], total


def actualizar_estado_usuario(
    usuario_id: str,
    *,
    activo: bool,
    actor_admin_id: str | None = None,
) -> UsuarioDTO:
    estado = obtener_estado()
    usuario = estado.usuarios.buscar_por_id(usuario_id)
    if usuario is None:
        raise NotFoundError("Usuario no encontrado.", code="USER_NOT_FOUND")
    ahora = estado.reloj.ahora()
    usuario.activo = activo
    usuario.actualizado_en = ahora
    guardado = estado.usuarios.guardar(usuario)
    if not activo:
        estado.sesiones.revocar_todas_de_usuario(usuario_id, ahora)
    estado.bus.publicar(
        EventoDominio(
            nombre="admin.usuario_desbloqueado" if activo else "admin.usuario_bloqueado",
            usuario_id=actor_admin_id,
            recurso_tipo="usuario",
            recurso_id=usuario_id,
            datos={"activo": activo, "correo": guardado.correo},
        )
    )
    return _a_dto(guardado)


def cambiar_rol_usuario(usuario_id: str, rol: UserRole) -> UsuarioDTO:
    estado = obtener_estado()
    usuario = estado.usuarios.buscar_por_id(usuario_id)
    if usuario is None:
        raise NotFoundError("Usuario no encontrado.", code="USER_NOT_FOUND")
    usuario.rol = rol
    usuario.actualizado_en = estado.reloj.ahora()
    return _a_dto(estado.usuarios.guardar(usuario))
