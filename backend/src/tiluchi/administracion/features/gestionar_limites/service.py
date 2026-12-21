"""Caso de uso RF-73: consultar y configurar límites de tamaño, duración y concurrencia."""

from __future__ import annotations

from tiluchi.administracion.domain.entidades import LimitesUsuario
from tiluchi.administracion.domain.puertos import RepositorioLimitesPort
from tiluchi.cuentas_acceso import api as cuentas_api
from tiluchi.shared.domain.errores import NotFoundError
from tiluchi.shared.domain.eventos import EventoDominio
from tiluchi.shared.domain.puertos import BusEventosPort, RelojPort


class ServicioGestionarLimites:
    def __init__(
        self,
        *,
        limites: RepositorioLimitesPort,
        reloj: RelojPort,
        bus: BusEventosPort,
    ) -> None:
        self._limites = limites
        self._reloj = reloj
        self._bus = bus

    def obtener(self, usuario_id: str) -> LimitesUsuario:
        return self._limites.buscar_por_usuario(usuario_id) or LimitesUsuario(
            usuario_id=usuario_id
        )

    def actualizar(
        self,
        *,
        usuario_id: str,
        max_tamano_mb: int,
        max_duracion_segundos: int,
        max_procesos_simultaneos: int,
        actor_admin_id: str,
    ) -> LimitesUsuario:
        if cuentas_api.obtener_usuario(usuario_id) is None:
            raise NotFoundError("Usuario no encontrado.", code="USER_NOT_FOUND")
        entidad = LimitesUsuario(
            usuario_id=usuario_id,
            max_tamano_mb=max_tamano_mb,
            max_duracion_segundos=max_duracion_segundos,
            max_procesos_simultaneos=max_procesos_simultaneos,
            actualizado_en=self._reloj.ahora(),
        )
        guardado = self._limites.guardar(entidad)
        self._bus.publicar(
            EventoDominio(
                nombre="admin.limites_actualizados",
                usuario_id=actor_admin_id,
                recurso_tipo="usuario",
                recurso_id=usuario_id,
                datos={
                    "max_tamano_mb": guardado.max_tamano_mb,
                    "max_duracion_segundos": guardado.max_duracion_segundos,
                    "max_procesos_simultaneos": guardado.max_procesos_simultaneos,
                },
            )
        )
        return guardado
