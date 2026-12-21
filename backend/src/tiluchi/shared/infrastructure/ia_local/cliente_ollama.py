"""Cliente HTTP genérico para Ollama local (:11434) — chat síncrono y streaming."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

import httpx

from tiluchi.shared.domain.errores import ExternalGatewayError, ServiceUnavailableError


class ClienteOllama:
    def __init__(
        self,
        base_url: str,
        modelo_defecto: str = "qwen3:4b",
        timeout: float = 90.0,
        *,
        think: bool = False,
        num_ctx: int = 4096,
        keep_alive: str = "2m",
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._modelo_defecto = modelo_defecto
        self._timeout = timeout
        self._think = think
        self._num_ctx = num_ctx
        self._keep_alive = keep_alive

    @property
    def modelo(self) -> str:
        return self._modelo_defecto

    def _cuerpo(self, mensajes: list[dict[str, str]], modelo: str | None, stream: bool) -> dict[str, Any]:
        # think=False evita que los modelos qwen3 "piensen" en voz alta (respuestas lentas).
        return {
            "model": modelo or self._modelo_defecto,
            "messages": mensajes,
            "stream": stream,
            "think": self._think,
            "keep_alive": self._keep_alive,
            "options": {"num_ctx": self._num_ctx},
        }

    def salud(self) -> dict[str, Any]:
        try:
            with httpx.Client(timeout=3.0) as cliente:
                resp = cliente.get(f"{self._base_url}/api/tags")
                resp.raise_for_status()
                modelos = [m.get("name") for m in resp.json().get("models", [])]
                return {"disponible": True, "modelos": modelos}
        except (httpx.HTTPError, ImportError, ValueError):
            return {"disponible": False, "modelos": []}

    def chat(
        self,
        mensajes: list[dict[str, str]],
        *,
        modelo: str | None = None,
        formato_json: bool = False,
    ) -> str:
        cuerpo = self._cuerpo(mensajes, modelo, stream=False)
        if formato_json:
            cuerpo["format"] = "json"
        try:
            with httpx.Client(timeout=self._timeout) as cliente:
                resp = cliente.post(f"{self._base_url}/api/chat", json=cuerpo)
                resp.raise_for_status()
                datos = resp.json()
                return str(datos.get("message", {}).get("content", "")).strip()
        except httpx.TimeoutException as exc:
            raise ExternalGatewayError("Ollama tardó demasiado en responder.", code="LLM_TIMEOUT") from exc
        except (httpx.HTTPError, ImportError, ValueError) as exc:
            raise ServiceUnavailableError("Ollama no está disponible.", code="LLM_UNAVAILABLE") from exc

    async def chat_stream(
        self,
        mensajes: list[dict[str, str]],
        *,
        modelo: str | None = None,
    ) -> AsyncIterator[str]:
        cuerpo = self._cuerpo(mensajes, modelo, stream=True)
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as cliente:
                async with cliente.stream("POST", f"{self._base_url}/api/chat", json=cuerpo) as resp:
                    resp.raise_for_status()
                    async for linea in resp.aiter_lines():
                        if not linea:
                            continue
                        bloque = json.loads(linea)
                        texto = bloque.get("message", {}).get("content", "")
                        if texto:
                            yield texto
        except (httpx.HTTPError, ImportError, ValueError) as exc:
            raise ServiceUnavailableError("Ollama no está disponible para streaming.", code="LLM_UNAVAILABLE") from exc
