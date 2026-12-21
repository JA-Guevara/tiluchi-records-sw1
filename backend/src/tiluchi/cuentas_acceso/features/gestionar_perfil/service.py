"""Casos de uso RF-05 + RF-06: ver/editar perfil y cambiar contraseña."""

from __future__ import annotations

from tiluchi.cuentas_acceso.domain.entidades import Usuario
from tiluchi.cuentas_acceso.domain.puertos import (
    RepositorioSesionesPort,
    RepositorioUsuariosPort,
)
from tiluchi.cuentas_acceso.domain.valores import PoliticaContrasena, validar_telefono
from tiluchi.shared.domain.errores import NotFoundError, UnauthorizedError
from tiluchi.shared.domain.eventos import EventoDominio
from tiluchi.shared.domain.puertos import (
    BusEventosPort,
    HasherContrasenaPort,
    RelojPort,
)


class ServicioGestionarPerfil:
    def __init__(
        self,
        *,
        usuarios: RepositorioUsuariosPort,
        sesiones: RepositorioSesionesPort,
        hasher: HasherContrasenaPort,
        reloj: RelojPort,
        bus: BusEventosPort,
    ) -> None:
        self._usuarios = usuarios
        self._sesiones = sesiones
        self._hasher = hasher
        self._reloj = reloj
        self._bus = bus
        self._politica = PoliticaContrasena()

    def obtener(self, usuario_id: str) -> Usuario:
        usuario = self._usuarios.buscar_por_id(usuario_id)
        if usuario is None:
            raise NotFoundError("Usuario no encontrado.", code="USER_NOT_FOUND")
        return usuario

    def actualizar(
        self,
        usuario_id: str,
        *,
        nombre: str | None = None,
        telefono: str | None = None,
    ) -> Usuario:
        usuario = self.obtener(usuario_id)
        if nombre is not None:
            limpio = nombre.strip()
            usuario.nombre = limpio or None
        if telefono is not None:
            usuario.telefono = validar_telefono(telefono)
        usuario.actualizado_en = self._reloj.ahora()
        return self._usuarios.guardar(usuario)

    def cambiar_contrasena(
        self,
        usuario_id: str,
        *,
        contrasena_actual: str,
        nueva_contrasena: str,
    ) -> None:
        usuario = self.obtener(usuario_id)
        if not self._hasher.verificar(contrasena_actual, usuario.hash_contrasena):
            raise UnauthorizedError(
                "La contraseña actual es incorrecta.", code="INVALID_CURRENT_PASSWORD"
            )
        self._politica.validar(nueva_contrasena)
        ahora = self._reloj.ahora()
        usuario.hash_contrasena = self._hasher.encriptar(nueva_contrasena)
        usuario.actualizado_en = ahora
        self._usuarios.guardar(usuario)
        self._sesiones.revocar_todas_de_usuario(usuario.id, ahora)
        self._bus.publicar(
            EventoDominio(
                nombre="cuentas.password_cambiada",
                usuario_id=usuario.id,
                recurso_tipo="usuario",
                recurso_id=usuario.id,
            )
        )
