"""Caso de uso RF-10: eliminar cuenta y todos sus proyectos, archivos y datos faciales."""

from __future__ import annotations

from tiluchi.cuentas_acceso.domain.puertos import (
    LimpiadorDatosUsuarioPort,
    RepositorioSesionesPort,
    RepositorioUsuariosPort,
)
from tiluchi.shared.domain.errores import NotFoundError, UnauthorizedError, ValidationError
from tiluchi.shared.domain.eventos import EventoDominio
from tiluchi.shared.domain.puertos import (
    BusEventosPort,
    HasherContrasenaPort,
    RelojPort,
)


class ServicioEliminarCuenta:
    def __init__(
        self,
        *,
        usuarios: RepositorioUsuariosPort,
        sesiones: RepositorioSesionesPort,
        hasher: HasherContrasenaPort,
        reloj: RelojPort,
        bus: BusEventosPort,
        limpiador: LimpiadorDatosUsuarioPort | None = None,
    ) -> None:
        self._usuarios = usuarios
        self._sesiones = sesiones
        self._hasher = hasher
        self._reloj = reloj
        self._bus = bus
        self._limpiador = limpiador

    def ejecutar(
        self,
        usuario_id: str,
        *,
        contrasena_actual: str,
        confirmar: bool,
    ) -> None:
        if not confirmar:
            raise ValidationError(
                "Debes confirmar explícitamente la eliminación permanente de tu cuenta.",
                code="ACCOUNT_DELETE_CONFIRMATION_REQUIRED",
            )
        usuario = self._usuarios.buscar_por_id(usuario_id)
        if usuario is None:
            raise NotFoundError("Usuario no encontrado.", code="USER_NOT_FOUND")
        if not self._hasher.verificar(contrasena_actual, usuario.hash_contrasena):
            raise UnauthorizedError(
                "Contraseña incorrecta para eliminar la cuenta.",
                code="INVALID_CREDENTIALS",
            )

        if self._limpiador is not None:
            self._limpiador.limpiar_datos_de_usuario(usuario_id)

        self._sesiones.revocar_todas_de_usuario(usuario_id, self._reloj.ahora())
        self._usuarios.eliminar(usuario_id)
        self._bus.publicar(
            EventoDominio(
                nombre="cuentas.cuenta_eliminada",
                usuario_id=usuario_id,
                recurso_tipo="usuario",
                recurso_id=usuario_id,
                datos={"correo": usuario.correo},
            )
        )
