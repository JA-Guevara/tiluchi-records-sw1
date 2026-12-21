"""Dependencias HTTP reutilizables (usuario autenticado, verificación admin, cookies)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from fastapi import Depends, Request

from tiluchi.shared.domain.enums import UserRole
from tiluchi.shared.domain.errores import ForbiddenError, UnauthorizedError

NOMBRE_COOKIE_REFRESH = "tiluchi_refresh_token"


@dataclass(frozen=True)
class UsuarioAutenticado:
    id: str
    correo: str
    nombre: str | None
    rol: UserRole
    activo: bool = True


_resolutor_usuario: Callable[[str], UsuarioAutenticado] | None = None


def configurar_resolutor_usuario(resolutor: Callable[[str], UsuarioAutenticado]) -> None:
    global _resolutor_usuario
    _resolutor_usuario = resolutor


def obtener_usuario_actual(request: Request) -> UsuarioAutenticado:
    cabecera = request.headers.get("Authorization", "")
    if not cabecera.lower().startswith("bearer "):
        raise UnauthorizedError("Se requiere autenticación Bearer.", code="AUTH_REQUIRED")
    token = cabecera.split(" ", 1)[1].strip()
    if not token or _resolutor_usuario is None:
        raise UnauthorizedError("Token de acceso ausente o servidor sin configurar.", code="AUTH_REQUIRED")
    usuario = _resolutor_usuario(token)
    if not usuario.activo:
        raise ForbiddenError("Tu cuenta se encuentra bloqueada.", code="ACCOUNT_BLOCKED")
    return usuario


def requerir_admin(
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
) -> UsuarioAutenticado:
    if usuario.rol != UserRole.ADMIN:
        raise ForbiddenError("Se requiere rol de administrador.", code="ADMIN_REQUIRED")
    return usuario
