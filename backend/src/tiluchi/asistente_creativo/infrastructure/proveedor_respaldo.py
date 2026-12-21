"""Proveedor de lenguaje del asistente: cadena IA_PROVEEDOR (Ollama/Gemini) + guía local identificada."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator

from tiluchi.shared.infrastructure.llm.cadena import CadenaLLM, emitir_por_palabras


class ProveedorLLMConRespaldo:
    """Usa la cadena configurada en .env; si nadie responde, devuelve una guía local marcada como respaldo."""

    def __init__(self, *, cadena: CadenaLLM) -> None:
        self._cadena = cadena

    @staticmethod
    def _respuesta_guia_local(mensajes: list[dict[str, str]], *, formato_json: bool) -> str:
        ultimo = mensajes[-1]["content"] if mensajes else ""
        if formato_json:
            if "etiquetas" in ultimo.lower() or "publicar" in ultimo.lower():
                return json.dumps(
                    {
                        "titulo": "Nuevo lanzamiento musical — TiluchiRecords",
                        "descripcion": "Producción audiovisual creada en TiluchiRecords Studio. ¡Escúchalo y compártelo!",
                        "etiquetas": ["musica", "videoclip", "karaoke", "tiluchirecords", "produccion"],
                    },
                    ensure_ascii=False,
                )
            return json.dumps(
                {
                    "escenas": [
                        {
                            "titulo": "Apertura atmosférica",
                            "descripcion": "Plano general presentando el ambiente del tema.",
                            "prompt_visual": f"establishing cinematic scene inspired by: {ultimo[:140]}",
                            "movimiento": "zoom",
                        },
                        {
                            "titulo": "Desarrollo narrativo",
                            "descripcion": "Plano medio acompañando el primer verso.",
                            "prompt_visual": f"expressive mid shot storytelling: {ultimo[:140]}",
                            "movimiento": "paneo",
                        },
                        {
                            "titulo": "Clímax del estribillo",
                            "descripcion": "Iluminación intensa y energía máxima en el coro.",
                            "prompt_visual": f"dramatic high energy chorus climax: {ultimo[:140]}",
                            "movimiento": "zoom",
                        },
                    ]
                },
                ensure_ascii=False,
            )
        sistema = mensajes[0]["content"] if mensajes and mensajes[0].get("role") == "system" else ""
        bajo = ultimo.lower()
        consejo = (
            "define primero el estilo visual, el formato (16:9 o 9:16) y revisa el guion antes de generar imágenes."
        )
        if "fall" in bajo or "error" in bajo:
            consejo = (
                "revisa el mensaje de error en Procesos, verifica que la IA local esté encendida y usa Reintentar."
            )
        elif "karaoke" in bajo or "calidad" in bajo or "Pantalla actual del usuario: karaoke" in sistema:
            consejo = (
                "usa Máxima calidad para una pista vocal más limpia o Rápido si solo quieres hacer una prueba veloz, "
                "y deja activa la revisión de letra antes de renderizar."
            )
        elif "reemplazo" in bajo or "consentimiento" in bajo or "Pantalla actual del usuario: reemplazo_facial" in sistema:
            consejo = (
                "usa una foto frontal bien iluminada sin lentes oscuros, registra primero el consentimiento "
                "y genera una vista previa de un fotograma antes de procesar todo el video."
            )
        return (
            "[Guía local sin IA generativa] En este momento la IA conversacional está en pausa o la GPU está ocupada. "
            f"Sobre tu consulta («{ultimo[:120]}»), te recomiendo esto: {consejo}"
        )

    def responder(
        self,
        mensajes: list[dict[str, str]],
        *,
        permitir_ollama: bool = True,
        formato_json: bool = False,
    ) -> tuple[str, str]:
        resultado = self._cadena.responder(
            mensajes, formato_json=formato_json, permitir_local=permitir_ollama
        )
        if resultado is not None:
            return resultado
        return self._respuesta_guia_local(mensajes, formato_json=formato_json), "respaldo_local"

    def responder_stream(
        self,
        mensajes: list[dict[str, str]],
        *,
        permitir_ollama: bool = True,
    ) -> tuple[AsyncIterator[str], str]:
        preparado = self._cadena.preparar_stream(mensajes, permitir_local=permitir_ollama)
        if preparado is not None:
            return preparado
        texto = self._respuesta_guia_local(mensajes, formato_json=False)
        return emitir_por_palabras(texto), "respaldo_local"
