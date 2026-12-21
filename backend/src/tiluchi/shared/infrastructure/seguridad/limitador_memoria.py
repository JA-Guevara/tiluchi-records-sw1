"""Limitador de intentos fallidos en memoria (RF-09: bloqueo contra fuerza bruta)."""

from __future__ import annotations

import threading
import time

from tiluchi.shared.domain.errores import TooManyRequestsError


class LimitadorIntentosMemoria:
    def __init__(self, max_intentos: int = 5, minutos_bloqueo: int = 15) -> None:
        self._max_intentos = max(1, max_intentos)
        self._segundos_bloqueo = max(1, minutos_bloqueo) * 60
        self._lock = threading.Lock()
        self._fallos: dict[str, list[float]] = {}
        self._bloqueado_hasta: dict[str, float] = {}

    def verificar_permitido(self, clave: str) -> None:
        ahora = time.monotonic()
        with self._lock:
            hasta = self._bloqueado_hasta.get(clave)
            if hasta is not None:
                if ahora < hasta:
                    restantes = max(1, int((hasta - ahora) // 60) + 1)
                    raise TooManyRequestsError(
                        f"Demasiados intentos fallidos. Intenta nuevamente en {restantes} min.",
                        code="ACCOUNT_TEMPORARILY_LOCKED",
                    )
                self._bloqueado_hasta.pop(clave, None)
                self._fallos.pop(clave, None)

    def registrar_fallo(self, clave: str) -> None:
        ahora = time.monotonic()
        ventana = ahora - self._segundos_bloqueo
        with self._lock:
            recientes = [t for t in self._fallos.get(clave, []) if t >= ventana]
            recientes.append(ahora)
            self._fallos[clave] = recientes
            if len(recientes) >= self._max_intentos:
                self._bloqueado_hasta[clave] = ahora + self._segundos_bloqueo

    def limpiar(self, clave: str) -> None:
        with self._lock:
            self._fallos.pop(clave, None)
            self._bloqueado_hasta.pop(clave, None)
