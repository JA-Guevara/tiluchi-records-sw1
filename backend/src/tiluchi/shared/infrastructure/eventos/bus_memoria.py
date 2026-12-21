"""Bus de eventos en memoria para desacoplar auditoría, limpieza y notificaciones."""

from __future__ import annotations

import logging
from collections.abc import Callable

from tiluchi.shared.domain.eventos import EventoDominio

logger = logging.getLogger(__name__)


class BusEventosMemoria:
    def __init__(self) -> None:
        self._suscriptores: dict[str, list[Callable[[EventoDominio], None]]] = {}

    def suscribir(self, nombre_evento: str, manejador: Callable[[EventoDominio], None]) -> None:
        self._suscriptores.setdefault(nombre_evento, []).append(manejador)

    def publicar(self, evento: EventoDominio) -> None:
        manejadores = list(self._suscriptores.get(evento.nombre, ())) + list(
            self._suscriptores.get("*", ())
        )
        for manejador in manejadores:
            try:
                manejador(evento)
            except Exception as exc:  # noqa: BLE001
                logger.warning("Error en suscriptor de evento '%s': %s", evento.nombre, exc)
