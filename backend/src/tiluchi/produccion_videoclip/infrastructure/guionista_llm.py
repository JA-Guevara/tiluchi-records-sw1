"""Guionista con la cadena IA_PROVEEDOR: Ollama o Gemini (RF-48): la IA propone y el backend valida/normaliza con respaldo determinista."""

from __future__ import annotations

import json
from typing import Any

from tiluchi.produccion_videoclip.domain.entidades import (
    AnalisisAudio,
    EscenaGuion,
    enriquecer_prompt_con_estilo,
)
from tiluchi.shared.domain.enums import EstiloMovimiento
from tiluchi.shared.domain.errores import DomainError
from tiluchi.shared.infrastructure.llm.cadena import CadenaLLM


class GuionistaLLM:
    def __init__(self, cadena: CadenaLLM) -> None:
        self._cadena = cadena

    def proponer_escenas(
        self,
        *,
        idea: str,
        estilo_visual: str,
        analisis: AnalisisAudio,
        movimiento_defecto: EstiloMovimiento,
    ) -> list[EscenaGuion]:
        prompt_sistema = (
            "Eres un director de videoclips musicales. Responde SOLO en JSON válido con la clave "
            "'escenas' (lista de objetos con: titulo, descripcion, prompt_visual en inglés)."
        )
        resumen_secciones = [s.a_dict() for s in analisis.secciones]
        prompt_usuario = (
            f"Idea del artista: {idea}\n"
            f"Estilo visual: {estilo_visual}\n"
            f"BPM: {analisis.bpm}, Duración: {analisis.duracion_segundos}s\n"
            f"Genera exactamente {len(analisis.secciones)} escenas alineadas a estas secciones: "
            f"{json.dumps(resumen_secciones, ensure_ascii=False)}"
        )
        try:
            respuesta = self._cadena.responder(
                [
                    {"role": "system", "content": prompt_sistema},
                    {"role": "user", "content": prompt_usuario},
                ],
                formato_json=True,
            )
            if respuesta is None:
                raise ValueError("Ningún proveedor de lenguaje respondió")
            crudo, _motor = respuesta
            escenas = self._validar_respuesta_llm(
                crudo, idea, estilo_visual, analisis, movimiento_defecto
            )
            if escenas:
                return escenas
        except (DomainError, json.JSONDecodeError, ValueError, KeyError):
            pass

        return self._respaldo_determinista(idea, estilo_visual, analisis, movimiento_defecto)

    @staticmethod
    def _validar_respuesta_llm(
        crudo: str,
        idea: str,
        estilo_visual: str,
        analisis: AnalisisAudio,
        movimiento_defecto: EstiloMovimiento,
    ) -> list[EscenaGuion]:
        datos: Any = json.loads(crudo)
        lista = datos.get("escenas") if isinstance(datos, dict) else datos
        if not isinstance(lista, list) or not lista:
            return []

        escenas: list[EscenaGuion] = []
        primer_estribillo_idx: int | None = None
        for idx, seccion in enumerate(analisis.secciones):
            item = lista[idx] if idx < len(lista) and isinstance(lista[idx], dict) else {}
            titulo = str(item.get("titulo") or f"{seccion.etiqueta}").strip()[:120]
            desc = str(item.get("descripcion") or f"Escena para {seccion.etiqueta}: {idea}").strip()[:500]
            prompt_raw = str(item.get("prompt_visual") or f"{idea}, {seccion.etiqueta}").strip()
            reutilizar: int | None = None
            if seccion.es_estribillo:
                if primer_estribillo_idx is None:
                    primer_estribillo_idx = idx
                else:
                    reutilizar = primer_estribillo_idx

            escenas.append(
                EscenaGuion(
                    indice=idx,
                    titulo=titulo,
                    descripcion=desc,
                    prompt_visual=enriquecer_prompt_con_estilo(prompt_raw, estilo_visual),
                    inicio_segundos=seccion.inicio,
                    fin_segundos=seccion.fin,
                    movimiento=movimiento_defecto,
                    reutilizar_escena_indice=reutilizar,
                )
            )
        return escenas

    @staticmethod
    def _respaldo_determinista(
        idea: str,
        estilo_visual: str,
        analisis: AnalisisAudio,
        movimiento_defecto: EstiloMovimiento,
    ) -> list[EscenaGuion]:
        planos = [
            "wide establishing shot",
            "medium tracking shot",
            "dynamic chorus climax shot with dramatic light",
            "close-up emotional silhouette",
            "atmospheric slow motion panorama",
        ]
        escenas: list[EscenaGuion] = []
        primer_estribillo: int | None = None
        for idx, sec in enumerate(analisis.secciones):
            reutilizar: int | None = None
            if sec.es_estribillo:
                if primer_estribillo is None:
                    primer_estribillo = idx
                else:
                    reutilizar = primer_estribillo
            plano = planos[idx % len(planos)]
            escenas.append(
                EscenaGuion(
                    indice=idx,
                    titulo=f"{sec.etiqueta} ({sec.inicio:.0f}s-{sec.fin:.0f}s)",
                    descripcion=f"{sec.etiqueta}: interpretación visual de '{idea}'",
                    prompt_visual=enriquecer_prompt_con_estilo(f"{idea}, {plano}", estilo_visual),
                    inicio_segundos=sec.inicio,
                    fin_segundos=sec.fin,
                    movimiento=movimiento_defecto,
                    reutilizar_escena_indice=reutilizar,
                )
            )
        return escenas
