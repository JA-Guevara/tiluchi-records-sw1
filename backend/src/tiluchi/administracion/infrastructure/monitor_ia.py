"""Adaptador de monitoreo de IA local (servidor de modelos :8100 + Ollama :11434 · RF-72)."""

from __future__ import annotations

from typing import Any

from tiluchi.shared.domain.errores import DomainError
from tiluchi.shared.infrastructure.ia_local.cliente_ollama import ClienteOllama
from tiluchi.shared.infrastructure.ia_local.cliente_servidor_modelos import (
    ClienteServidorModelos,
)


class MonitorIALocalHttp:
    def __init__(
        self,
        *,
        cliente_modelos: ClienteServidorModelos,
        cliente_ollama: ClienteOllama,
    ) -> None:
        self._modelos = cliente_modelos
        self._ollama = cliente_ollama

    def estado_servidor_modelos(self) -> dict[str, Any]:
        try:
            datos = self._modelos.salud()
            return {"disponible": True, **datos}
        except DomainError as exc:
            return {"disponible": False, "detalle": exc.message}

    def modelos_disponibles(self) -> list[dict[str, Any]]:
        try:
            resp = self._modelos.modelos()
            return list(resp.get("modelos") or [])
        except DomainError:
            return []

    def estado_ollama(self) -> dict[str, Any]:
        return self._ollama.salud()
