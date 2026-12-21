"""Control de frecuencia por usuario para el asistente (RNF-SEG-07)."""

from __future__ import annotations

import threading
from collections import deque
from datetime import datetime, timedelta

from tiluchi.shared.domain.errores import TooManyRequestsError
from tiluchi.shared.domain.puertos import RelojPort


class ControlFrecuenciaAsistente:
    """Limita mensajes por usuario en una ventana deslizante para proteger la GPU y cuota."""

    def __init__(
        self,
        reloj: RelojPort,
        *,
        max_mensajes: int = 20,
        ventana_segundos: int = 60,
    ) -> None:
        self._reloj = reloj
        self._max = max_mensajes
        self._ventana = timedelta(seconds=ventana_segundos)
        self._registro: dict[str, deque[datetime]] = {}
        self._lock = threading.Lock()

    def verificar_y_registrar(self, usuario_id: str) -> None:
        ahora = self._reloj.ahora()
        corte = ahora - self._ventana
        with self._lock:
            cola = self._registro.setdefault(usuario_id, deque())
            while cola and cola[0] <= corte:
                cola.popleft()
            if len(cola) >= self._max:
                raise TooManyRequestsError(
                    "Enviaste demasiados mensajes seguidos al asistente. Espera unos segundos.",
                    code="ASSISTANT_RATE_LIMITED",
                )
            cola.append(ahora)

    def limpiar(self) -> None:
        with self._lock:
            self._registro.clear()
