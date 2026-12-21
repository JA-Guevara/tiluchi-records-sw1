"""Comprueba si el servidor de modelos de ia-local está encendido (con caché corta)."""

from __future__ import annotations

import time
from typing import Any


class DisponibilidadServidorModelos:
    """Consulta ``GET /salud`` como mucho cada ``segundos_cache`` para no saturar ia-local."""

    def __init__(self, cliente: Any, segundos_cache: float = 5.0) -> None:
        self._cliente = cliente
        self._segundos_cache = segundos_cache
        self._ultimo: tuple[float, bool] | None = None

    def servidor_modelos_disponible(self) -> bool:
        ahora = time.monotonic()
        if self._ultimo is not None and ahora - self._ultimo[0] < self._segundos_cache:
            return self._ultimo[1]
        try:
            disponible = self._cliente.salud().get("estado") == "ok"
        except Exception:
            disponible = False
        self._ultimo = (ahora, disponible)
        return disponible
