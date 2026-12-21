"""Caso de uso RF-07: rotación segura de token refresh con detección de reuso."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta

from tiluchi.cuentas_acceso.domain.entidades import SesionRefresh
from tiluchi.cuentas_acceso.domain.puertos import (
    RepositorioSesionesPort,
    RepositorioUsuariosPort,
)
from tiluchi.shared.domain.errores import ForbiddenError, UnauthorizedError
from tiluchi.shared.domain.puertos import ProveedorTokenPort, RelojPort
from tiluchi.shared.domain.tipos import nuevo_id


@dataclass(frozen=True)
class ResultadoRenovacion:
    access_token: str
    nuevo_refresh_token: str


class ServicioRenovarSesion:
    def __init__(
        self,
        *,
        usuarios: RepositorioUsuariosPort,
        sesiones: RepositorioSesionesPort,
        tokens: ProveedorTokenPort,
        reloj: RelojPort,
        dias_refresh: int = 14,
    ) -> None:
        self._usuarios = usuarios
        self._sesiones = sesiones
        self._tokens = tokens
        self._reloj = reloj
        self._dias_refresh = dias_refresh

    def ejecutar(
        self,
        *,
        refresh_token: str | None,
        ip: str | None = None,
        user_agent: str | None = None,
    ) -> ResultadoRenovacion:
        if not refresh_token:
            raise UnauthorizedError("No se encontró sesión de renovación.", code="REFRESH_REQUIRED")

        ahora = self._reloj.ahora()
        sesion = self._sesiones.buscar_por_hash(self._tokens.hash_token(refresh_token))
        if sesion is None:
            raise UnauthorizedError("Sesión de renovación inválida.", code="REFRESH_INVALID")

        if sesion.revocado_en is not None:
            # Posible robo/reuso de refresh token: revocar toda la familia
            self._sesiones.revocar_familia(sesion.familia_id, ahora)
            raise UnauthorizedError(
                "Sesión comprometida; inicia sesión nuevamente.", code="REFRESH_REUSED"
            )

        if not sesion.esta_vigente(ahora):
            raise UnauthorizedError("La sesión ha expirado.", code="REFRESH_EXPIRED")

        usuario = self._usuarios.buscar_por_id(sesion.usuario_id)
        if usuario is None:
            raise UnauthorizedError("Usuario no encontrado.", code="USER_NOT_FOUND")
        if not usuario.activo:
            self._sesiones.revocar_todas_de_usuario(usuario.id, ahora)
            raise ForbiddenError("Tu cuenta está bloqueada.", code="ACCOUNT_BLOCKED")

        self._sesiones.revocar_por_id(sesion.id, ahora)
        nuevo_refresh = self._tokens.generar_token_opaco()
        self._sesiones.guardar(
            SesionRefresh(
                id=nuevo_id(),
                usuario_id=usuario.id,
                token_hash=self._tokens.hash_token(nuevo_refresh),
                familia_id=sesion.familia_id,
                expira_en=ahora + timedelta(days=self._dias_refresh),
                revocado_en=None,
                creado_en=ahora,
                user_agent=user_agent,
                ip=ip,
            )
        )
        access = self._tokens.emitir_acceso(usuario.id, usuario.correo, usuario.rol.value)
        return ResultadoRenovacion(access_token=access, nuevo_refresh_token=nuevo_refresh)
