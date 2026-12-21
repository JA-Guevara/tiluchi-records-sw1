"""Cliente HTTP genérico para Gemini (API REST de Google). Sin lógica de negocio."""

from __future__ import annotations

from typing import Any

import httpx

from tiluchi.shared.domain.errores import ServiceUnavailableError

_URL_BASE = "https://generativelanguage.googleapis.com/v1beta/models"


class ClienteGemini:
    nombre = "gemini"

    def __init__(self, api_key: str, modelo: str, timeout: float = 30.0) -> None:
        self._api_key = api_key.strip()
        self._modelo = modelo.strip()
        self._timeout = timeout

    @property
    def modelo(self) -> str:
        return self._modelo

    def configurado(self) -> bool:
        return bool(self._api_key and self._modelo)

    def chat(self, mensajes: list[dict[str, str]], *, formato_json: bool = False) -> str:
        if not self.configurado():
            raise ServiceUnavailableError("Gemini no está configurado.", code="LLM_NOT_CONFIGURED")
        sistema = "\n".join(m["content"] for m in mensajes if m.get("role") == "system")
        contenidos = [
            {
                "role": "model" if m.get("role") == "assistant" else "user",
                "parts": [{"text": m.get("content", "")}],
            }
            for m in mensajes
            if m.get("role") != "system"
        ]
        cuerpo: dict[str, Any] = {"contents": contenidos or [{"role": "user", "parts": [{"text": ""}]}]}
        if sistema:
            cuerpo["systemInstruction"] = {"parts": [{"text": sistema}]}
        if formato_json:
            cuerpo["generationConfig"] = {"responseMimeType": "application/json"}
        try:
            with httpx.Client(timeout=self._timeout) as cliente:
                resp = cliente.post(
                    f"{_URL_BASE}/{self._modelo}:generateContent",
                    headers={"x-goog-api-key": self._api_key},
                    json=cuerpo,
                )
                resp.raise_for_status()
                datos = resp.json()
        except (httpx.HTTPError, ImportError, ValueError) as exc:
            raise ServiceUnavailableError("Gemini no respondió.", code="LLM_UNAVAILABLE") from exc
        candidatos = datos.get("candidates") or []
        partes = (candidatos[0].get("content", {}).get("parts") or []) if candidatos else []
        texto = "".join(str(p.get("text", "")) for p in partes).strip()
        if not texto:
            raise ServiceUnavailableError("Gemini devolvió una respuesta vacía.", code="LLM_EMPTY")
        return texto
