"""Cadena de proveedores de lenguaje controlada por IA_PROVEEDOR (mismo criterio que el diagramador).

- auto / ollama -> Ollama local y, si está apagado o falla, Gemini.
- gemini        -> Gemini y, si falla o no hay clave, Ollama local.
- reglas        -> ningún proveedor: el módulo usa su propio respaldo identificado.

Es técnica y genérica: no conoce prompts ni reglas de negocio. Cada módulo decide qué
hacer cuando la cadena no puede responder (devuelve ``None``).
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from typing import Any, Protocol

from tiluchi.shared.domain.errores import DomainError

logger = logging.getLogger(__name__)

MODOS_VALIDOS = ("auto", "ollama", "gemini", "reglas")


class _ProveedorChat(Protocol):
    nombre: str

    def chat(self, mensajes: list[dict[str, str]], *, formato_json: bool = False) -> str: ...


class AdaptadorOllamaChat:
    """Expone ClienteOllama con la misma forma que el resto de proveedores de la cadena."""

    nombre = "ollama"

    def __init__(self, cliente: Any) -> None:
        self.cliente = cliente

    def disponible(self) -> bool:
        return bool(self.cliente.salud().get("disponible"))

    def chat(self, mensajes: list[dict[str, str]], *, formato_json: bool = False) -> str:
        return self.cliente.chat(mensajes, formato_json=formato_json)


class CadenaLLM:
    def __init__(self, *, modo: str, ollama: Any, gemini: Any) -> None:
        modo = (modo or "auto").strip().lower()
        self.modo = modo if modo in MODOS_VALIDOS else "auto"
        self._ollama = AdaptadorOllamaChat(ollama)
        self._gemini = gemini

    def _orden(self, *, permitir_local: bool) -> list[_ProveedorChat]:
        if self.modo == "reglas":
            return []
        locales: list[_ProveedorChat] = [self._ollama] if permitir_local else []
        nube: list[_ProveedorChat] = [self._gemini] if self._gemini.configurado() else []
        return [*nube, *locales] if self.modo == "gemini" else [*locales, *nube]

    def responder(
        self,
        mensajes: list[dict[str, str]],
        *,
        formato_json: bool = False,
        permitir_local: bool = True,
    ) -> tuple[str, str] | None:
        """Devuelve (texto, motor) del primer proveedor que responda, o None."""
        for proveedor in self._orden(permitir_local=permitir_local):
            try:
                texto = proveedor.chat(mensajes, formato_json=formato_json)
                if texto:
                    return texto, proveedor.nombre
            except DomainError as exc:
                logger.info("Proveedor %s no respondió (%s); probando respaldo.", proveedor.nombre, exc.code)
        return None

    def preparar_stream(
        self, mensajes: list[dict[str, str]], *, permitir_local: bool = True
    ) -> tuple[AsyncIterator[str], str] | None:
        """Streaming real solo con Ollama; los demás proveedores se emiten por palabras."""
        for proveedor in self._orden(permitir_local=permitir_local):
            if proveedor is self._ollama:
                if self._ollama.disponible():
                    return self._ollama.cliente.chat_stream(mensajes), "ollama"
                continue
            try:
                texto = proveedor.chat(mensajes)
            except DomainError:
                continue
            if texto:
                return emitir_por_palabras(texto), proveedor.nombre
        return None

    def estado(self, *, permitir_local: bool = True) -> dict[str, Any]:
        ollama_ok = self._ollama.disponible() if self.modo != "reglas" else False
        gemini_ok = self._gemini.configurado() and self.modo != "reglas"
        activo = "reglas"
        for proveedor in self._orden(permitir_local=permitir_local):
            if proveedor is self._ollama and ollama_ok:
                activo = f"ollama ({self._ollama.cliente.modelo})"
                break
            if proveedor is self._gemini and gemini_ok:
                activo = f"gemini ({self._gemini.modelo})"
                break
        return {
            "configurado": self.modo,
            "proveedor_activo": activo,
            "ollama_disponible": ollama_ok,
            "gemini_configurado": gemini_ok,
        }


async def emitir_por_palabras(texto: str) -> AsyncIterator[str]:
    palabras = texto.split(" ")
    for idx, palabra in enumerate(palabras):
        yield palabra + (" " if idx < len(palabras) - 1 else "")
