"""Caso de uso RF-01: registrar nuevo usuario y emitir sesión inicial."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta

from tiluchi.cuentas_acceso.domain.entidades import SesionRefresh, Usuario
from tiluchi.cuentas_acceso.domain.puertos import (
    RepositorioSesionesPort,
    RepositorioUsuariosPort,
)
from tiluchi.cuentas_acceso.domain.valores import Correo, PoliticaContrasena
from tiluchi.shared.domain.enums import UserRole
from tiluchi.shared.domain.errores import ConflictError
from tiluchi.shared.domain.eventos import EventoDominio
from tiluchi.shared.domain.puertos import (
    BusEventosPort,
    HasherContrasenaPort,
    ProveedorTokenPort,
    RelojPort,
)
from tiluchi.shared.domain.tipos import nuevo_id


@dataclass(frozen=True)
class ResultadoRegistro:
    access_token: str
    refresh_token: str
    usuario: Usuario


class ServicioRegistrarUsuario:
    def __init__(
        self,
        *,
        usuarios: RepositorioUsuariosPort,
        sesiones: RepositorioSesionesPort,
        hasher: HasherContrasenaPort,
        tokens: ProveedorTokenPort,
        reloj: RelojPort,
        bus: BusEventosPort,
        dias_refresh: int = 14,
    ) -> None:
        self._usuarios = usuarios
        self._sesiones = sesiones
        self._hasher = hasher
        self._tokens = tokens
        self._reloj = reloj
        self._bus = bus
        self._dias_refresh = dias_refresh
        self._politica = PoliticaContrasena()

    def ejecutar(
        self,
        *,
        correo: str,
        contrasena: str,
        nombre: str | None = None,
        ip: str | None = None,
        user_agent: str | None = None,
    ) -> ResultadoRegistro:
        correo_val = Correo(correo).valor
        self._politica.validar(contrasena)

        if self._usuarios.buscar_por_correo(correo_val) is not None:
            raise ConflictError("El correo ya está registrado.", code="EMAIL_ALREADY_EXISTS")

        ahora = self._reloj.ahora()
        usuario = Usuario(
            id=nuevo_id(),
            correo=correo_val,
            hash_contrasena=self._hasher.encriptar(contrasena),
            nombre=nombre.strip() if nombre else None,
            telefono=None,
            rol=UserRole.USER,
            activo=True,
            creado_en=ahora,
            actualizado_en=ahora,
        )
        usuario = self._usuarios.guardar(usuario)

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
                nombre="cuentas.usuario_registrado",
                usuario_id=usuario.id,
                recurso_tipo="usuario",
                recurso_id=usuario.id,
                datos={"correo": usuario.correo},
            )
        )
        return ResultadoRegistro(
            access_token=access_token, refresh_token=refresh_plano, usuario=usuario
        )
