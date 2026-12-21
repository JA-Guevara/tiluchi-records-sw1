"""Crea el aviso de un evento de dominio y deja sus entregas push pendientes (outbox).

No tiene router: se ejecuta suscrito al bus de eventos, en la API o en el worker.
"""

from __future__ import annotations

from tiluchi.notificaciones.domain.entidades import Aviso, CanalPush
from tiluchi.notificaciones.domain.puertos import (
    CanalPushPort,
    RepositorioAvisosPort,
    RepositorioDispositivosPort,
)
from tiluchi.notificaciones.domain.reglas import construir_aviso, planificar_entregas
from tiluchi.shared.domain.eventos import EventoDominio
from tiluchi.shared.domain.puertos import RelojPort


class ServicioRegistrarAvisos:
    def __init__(
        self,
        avisos: RepositorioAvisosPort,
        dispositivos: RepositorioDispositivosPort,
        canales: dict[CanalPush, CanalPushPort],
        reloj: RelojPort,
    ) -> None:
        self._avisos = avisos
        self._dispositivos = dispositivos
        self._canales = canales
        self._reloj = reloj

    def manejar(self, evento: EventoDominio) -> Aviso | None:
        ahora = self._reloj.ahora()
        aviso = construir_aviso(evento, ahora)
        if aviso is None:
            return None
        activos = {c for c, canal in self._canales.items() if canal.habilitado()}
        entregas = planificar_entregas(
            aviso,
            self._avisos.obtener_preferencias(aviso.usuario_id),
            self._dispositivos.listar(aviso.usuario_id) if activos else [],
            activos,
            ahora,
        )
        return self._avisos.guardar_con_entregas(aviso, entregas)
