"""RF-64 / NRF-01, NRF-07: bandeja de avisos del usuario."""

from __future__ import annotations

from tiluchi.notificaciones.domain.entidades import Aviso
from tiluchi.notificaciones.domain.puertos import RepositorioAvisosPort
from tiluchi.shared.domain.errores import NotFoundError
from tiluchi.shared.domain.puertos import RelojPort


class ServicioBandejaAvisos:
    def __init__(self, avisos: RepositorioAvisosPort, reloj: RelojPort) -> None:
        self._avisos = avisos
        self._reloj = reloj

    def listar(self, usuario_id: str, limite: int, solo_no_leidos: bool) -> list[Aviso]:
        return self._avisos.listar(usuario_id, limite, solo_no_leidos)

    def contar_no_leidos(self, usuario_id: str) -> int:
        return self._avisos.contar_no_leidos(usuario_id)

    def marcar_leido(self, id: str, usuario_id: str) -> None:
        if not self._avisos.marcar_leido(id, usuario_id, self._reloj.ahora()):
            raise NotFoundError("Notificacion no encontrada.", code="NOTIFICATION_NOT_FOUND")

    def marcar_todos(self, usuario_id: str) -> int:
        return self._avisos.marcar_todos_leidos(usuario_id, self._reloj.ahora())
