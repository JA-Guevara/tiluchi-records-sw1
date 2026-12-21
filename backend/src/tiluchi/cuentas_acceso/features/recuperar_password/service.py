"""Casos de uso RF-03 + RF-04: solicitud y restablecimiento seguro de contraseña."""

from __future__ import annotations

from datetime import timedelta

from tiluchi.cuentas_acceso.domain.entidades import TokenRestablecimiento
from tiluchi.cuentas_acceso.domain.puertos import (
    EnviadorCorreoPort,
    RepositorioResetPort,
    RepositorioSesionesPort,
    RepositorioUsuariosPort,
)
from tiluchi.cuentas_acceso.domain.valores import Correo, PoliticaContrasena
from tiluchi.shared.domain.errores import ValidationError
from tiluchi.shared.domain.eventos import EventoDominio
from tiluchi.shared.domain.puertos import (
    BusEventosPort,
    HasherContrasenaPort,
    LimitadorIntentosPort,
    ProveedorTokenPort,
    RelojPort,
)
from tiluchi.shared.domain.tipos import nuevo_id


class ServicioRecuperarPassword:
    def __init__(
        self,
        *,
        usuarios: RepositorioUsuariosPort,
        sesiones: RepositorioSesionesPort,
        resets: RepositorioResetPort,
        correo: EnviadorCorreoPort,
        hasher: HasherContrasenaPort,
        tokens: ProveedorTokenPort,
        reloj: RelojPort,
        limitador: LimitadorIntentosPort,
        bus: BusEventosPort,
        minutos_expiracion: int = 30,
    ) -> None:
        self._usuarios = usuarios
        self._sesiones = sesiones
        self._resets = resets
        self._correo = correo
        self._hasher = hasher
        self._tokens = tokens
        self._reloj = reloj
        self._limitador = limitador
        self._bus = bus
        self._minutos_expiracion = minutos_expiracion
        self._politica = PoliticaContrasena()

    def solicitar(self, *, correo: str, ip: str | None = None) -> None:
        correo_norm = Correo(correo).valor
        clave = f"reset:{correo_norm}:{ip or 'local'}"
        self._limitador.verificar_permitido(clave)
        self._limitador.registrar_fallo(clave)

        usuario = self._usuarios.buscar_por_correo(correo_norm)
        if usuario is None or not usuario.activo:
            return

        ahora = self._reloj.ahora()
        expira_en = ahora + timedelta(minutes=self._minutos_expiracion)
        token_plano = self._tokens.generar_token_opaco()
        self._resets.guardar(
            TokenRestablecimiento(
                id=nuevo_id(),
                usuario_id=usuario.id,
                token_hash=self._tokens.hash_token(token_plano),
                expira_en=expira_en,
                usado_en=None,
                creado_en=ahora,
            )
        )
        self._correo.enviar_recuperacion(usuario.correo, token_plano, expira_en)
        self._bus.publicar(
            EventoDominio(
                nombre="cuentas.recuperacion_solicitada",
                usuario_id=usuario.id,
                recurso_tipo="usuario",
                recurso_id=usuario.id,
                datos={"ip": ip},
            )
        )

    def restablecer(self, *, token: str, nueva_contrasena: str) -> None:
        self._politica.validar(nueva_contrasena)
        ahora = self._reloj.ahora()
        registro = self._resets.buscar_por_hash(self._tokens.hash_token(token.strip()))
        if registro is None or not registro.es_valido(ahora):
            raise ValidationError(
                "El enlace de recuperación es inválido o ya expiró.",
                code="RESET_TOKEN_INVALID",
            )

        usuario = self._usuarios.buscar_por_id(registro.usuario_id)
        if usuario is None:
            raise ValidationError("No se encontró la cuenta asociada.", code="RESET_TOKEN_INVALID")

        usuario.hash_contrasena = self._hasher.encriptar(nueva_contrasena)
        usuario.actualizado_en = ahora
        self._usuarios.guardar(usuario)
        self._resets.marcar_usado(registro.id, ahora)
        self._sesiones.revocar_todas_de_usuario(usuario.id, ahora)
        self._bus.publicar(
            EventoDominio(
                nombre="cuentas.password_restablecida",
                usuario_id=usuario.id,
                recurso_tipo="usuario",
                recurso_id=usuario.id,
            )
        )
