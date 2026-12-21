"""Caso de uso RF-02 + RF-07 + RF-09: iniciar sesión con bloqueo contra fuerza bruta."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta

from tiluchi.cuentas_acceso.domain.entidades import SesionRefresh, Usuario
from tiluchi.cuentas_acceso.domain.puertos import (
    RepositorioSesionesPort,
    RepositorioUsuariosPort,
)
from tiluchi.cuentas_acceso.domain.valores import Correo
from tiluchi.shared.domain.errores import ForbiddenError, UnauthorizedError
from tiluchi.shared.domain.eventos import EventoDominio
from tiluchi.shared.domain.puertos import (
    BusEventosPort,
    HasherContrasenaPort,
    LimitadorIntentosPort,
    ProveedorTokenPort,
    RelojPort,
)
from tiluchi.shared.domain.tipos import nuevo_id


@dataclass(frozen=True)
class ResultadoInicioSesion:
    access_token: str
    refresh_token: str
    usuario: Usuario


class ServicioIniciarSesion:
    def __init__(
        self,
        *,
        usuarios: RepositorioUsuariosPort,
        sesiones: RepositorioSesionesPort,
        hasher: HasherContrasenaPort,
        tokens: ProveedorTokenPort,
        reloj: RelojPort,
        limitador: LimitadorIntentosPort,
        bus: BusEventosPort,
        dias_refresh: int = 14,
    ) -> None:
        self._usuarios = usuarios
        self._sesiones = sesiones
        self._hasher = hasher
        self._tokens = tokens
        self._reloj = reloj
        self._limitador = limitador
        self._bus = bus
        self._dias_refresh = dias_refresh

    def ejecutar(
        self,
        *,
        correo: str,
        contrasena: str,
        ip: str | None = None,
        user_agent: str | None = None,
    ) -> ResultadoInicioSesion:
        correo_norm = Correo(correo).valor
        clave_limite = f"login:{correo_norm}:{ip or 'local'}"
        self._limitador.verificar_permitido(clave_limite)

        usuario = self._usuarios.buscar_por_correo(correo_norm)
        if usuario is None or not self._hasher.verificar(contrasena, usuario.hash_contrasena):
            self._limitador.registrar_fallo(clave_limite)
            self._bus.publicar(
                EventoDominio(
                    nombre="cuentas.login_fallido",
                    usuario_id=usuario.id if usuario else None,
                    datos={"correo": correo_norm, "ip": ip},
                )
            )
            raise UnauthorizedError("Credenciales inválidas.", code="INVALID_CREDENTIALS")

        if not usuario.activo:
            raise ForbiddenError("Tu cuenta está bloqueada.", code="ACCOUNT_BLOCKED")

        self._limitador.limpiar(clave_limite)
        ahora = self._reloj.ahora()
        access_token = self._tokens.emitir_acceso(usuario.id, usuario.correo, usuario.rol.value)
        refresh_plano = self._tokens.generar_token_opaco()
        self._sesiones.guardar(
            SesionRefresh(
                id=nuevo_id(),
                usuario_id=usuario.id,
                token_hash=self._tokens.hash_token(refresh_plano),
                familia_id=nuevo_id(),
                expira_en=ahora + timedelta(days=self._dias_refresh),
                revocado_en=None,
                creado_en=ahora,
                user_agent=user_agent,
                ip=ip,
            )
        )
        self._bus.publicar(
            EventoDominio(
                nombre="cuentas.sesion_iniciada",
                usuario_id=usuario.id,
                recurso_tipo="usuario",
                recurso_id=usuario.id,
                datos={"ip": ip},
            )
        )
        return ResultadoInicioSesion(
            access_token=access_token, refresh_token=refresh_plano, usuario=usuario
        )
