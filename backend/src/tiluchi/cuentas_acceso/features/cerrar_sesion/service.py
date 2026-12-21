"""Caso de uso RF-08: cerrar sesión en este dispositivo o en todos."""

from __future__ import annotations

from tiluchi.cuentas_acceso.domain.puertos import RepositorioSesionesPort
from tiluchi.shared.domain.puertos import ProveedorTokenPort, RelojPort


class ServicioCerrarSesion:
    def __init__(
        self,
        *,
        sesiones: RepositorioSesionesPort,
        tokens: ProveedorTokenPort,
        reloj: RelojPort,
    ) -> None:
        self._sesiones = sesiones
        self._tokens = tokens
        self._reloj = reloj

    def cerrar_actual(self, refresh_token: str | None) -> int:
        if not refresh_token:
            return 0
        sesion = self._sesiones.buscar_por_hash(self._tokens.hash_token(refresh_token))
        if sesion is None or sesion.revocado_en is not None:
            return 0
        self._sesiones.revocar_por_id(sesion.id, self._reloj.ahora())
        return 1

    def cerrar_todas(self, usuario_id: str) -> int:
        return self._sesiones.revocar_todas_de_usuario(usuario_id, self._reloj.ahora())
