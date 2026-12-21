"""Casos de uso RF-66 + RF-67: proponer ideas de guion y metadatos de publicación validados."""

from __future__ import annotations

import json
from typing import Any

from tiluchi.asistente_creativo.domain.entidades import (
    PROMPT_SISTEMA_TILUCHI,
    PropuestaEscenaIdea,
    SugerenciaPublicacion,
    sanear_mensaje_usuario,
)
from tiluchi.asistente_creativo.domain.puertos import ProveedorLLMPort
from tiluchi.orquestacion_procesos import api as procesos_api
from tiluchi.proyectos_estudio import api as proyectos_api


class ServicioSugerirContenido:
    def __init__(self, *, llm: ProveedorLLMPort) -> None:
        self._llm = llm

    def proponer_ideas_guion(
        self,
        *,
        proyecto_id: str,
        usuario_id: str,
        tematica: str,
        estilo_visual: str = "cinematografico",
        cantidad_escenas: int = 4,
    ) -> tuple[list[PropuestaEscenaIdea], str]:
        proyecto = proyectos_api.verificar_propiedad(proyecto_id, usuario_id)
        tema_limpio = sanear_mensaje_usuario(tematica)
        gpu_ocupada = procesos_api.hay_proceso_gpu_activo()

        mensajes = [
            {
                "role": "system",
                "content": (
                    PROMPT_SISTEMA_TILUCHI
                    + " Responde SOLO JSON con clave 'escenas': lista de objetos "
                    "{titulo, descripcion, prompt_visual, movimiento ('zoom'|'paneo'|'svd')}."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Proyecto: {proyecto.titulo}. Temática: {tema_limpio}. "
                    f"Estilo: {estilo_visual}. Genera {cantidad_escenas} escenas listas para guion."
                ),
            },
        ]
        crudo, proveedor = self._llm.responder(
            mensajes, permitir_ollama=not gpu_ocupada, formato_json=True
        )
        escenas = self._parsear_escenas(crudo, tema_limpio, cantidad_escenas)
        return escenas, proveedor

    def sugerir_publicacion(
        self,
        *,
        proyecto_id: str,
        usuario_id: str,
        plataforma: str = "youtube",
        genero_musical: str | None = None,
        notas: str | None = None,
    ) -> SugerenciaPublicacion:
        proyecto = proyectos_api.verificar_propiedad(proyecto_id, usuario_id)
        gpu_ocupada = procesos_api.hay_proceso_gpu_activo()
        mensajes = [
            {
                "role": "system",
                "content": (
                    PROMPT_SISTEMA_TILUCHI
                    + " Responde SOLO JSON con claves: titulo, descripcion, etiquetas (lista de strings)."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Sugiere cómo publicar en {plataforma} el proyecto '{proyecto.titulo}'. "
                    f"Descripción: {proyecto.descripcion or 'N/A'}. "
                    f"Género: {genero_musical or 'general'}. Notas: {notas or 'N/A'}."
                ),
            },
        ]
        crudo, proveedor = self._llm.responder(
            mensajes, permitir_ollama=not gpu_ocupada, formato_json=True
        )
        return self._parsear_publicacion(crudo, proyecto.titulo, proveedor)

    @staticmethod
    def _parsear_escenas(
        crudo: str, tematica: str, cantidad: int
    ) -> list[PropuestaEscenaIdea]:
        try:
            datos: Any = json.loads(crudo)
            lista = datos.get("escenas") if isinstance(datos, dict) else datos
        except json.JSONDecodeError:
            lista = None

        propuestas: list[PropuestaEscenaIdea] = []
        if isinstance(lista, list):
            for idx, item in enumerate(lista[:cantidad]):
                if not isinstance(item, dict):
                    continue
                mov = str(item.get("movimiento", "zoom")).lower()
                if mov not in {"zoom", "paneo", "svd"}:
                    mov = "zoom"
                propuestas.append(
                    PropuestaEscenaIdea(
                        titulo=str(item.get("titulo") or f"Escena {idx + 1}")[:120],
                        descripcion=str(item.get("descripcion") or tematica)[:500],
                        prompt_visual=str(
                            item.get("prompt_visual") or f"{tematica}, scene {idx + 1}"
                        )[:800],
                        movimiento=mov,
                    )
                )
        if not propuestas:
            for idx in range(cantidad):
                propuestas.append(
                    PropuestaEscenaIdea(
                        titulo=f"Escena {idx + 1}",
                        descripcion=f"Propuesta visual {idx + 1} para {tematica}",
                        prompt_visual=f"{tematica}, dynamic music video shot {idx + 1}",
                        movimiento="zoom" if idx % 2 == 0 else "paneo",
                    )
                )
        return propuestas

    @staticmethod
    def _parsear_publicacion(
        crudo: str, titulo_proyecto: str, proveedor: str
    ) -> SugerenciaPublicacion:
        try:
            datos = json.loads(crudo)
            if isinstance(datos, dict):
                titulo = str(datos.get("titulo") or titulo_proyecto).strip()[:140]
                descripcion = str(datos.get("descripcion") or "").strip()[:2000]
                etiquetas_raw = datos.get("etiquetas") or []
                etiquetas = [
                    str(tag).strip().lstrip("#")
                    for tag in etiquetas_raw
                    if str(tag).strip()
                ][:15]
                if titulo and descripcion:
                    return SugerenciaPublicacion(
                        titulo=titulo,
                        descripcion=descripcion,
                        etiquetas=etiquetas or ["musica", "tiluchirecords"],
                        proveedor=proveedor,
                    )
        except json.JSONDecodeError:
            pass
        return SugerenciaPublicacion(
            titulo=f"{titulo_proyecto} (Video Oficial)",
            descripcion=f"Disfruta de '{titulo_proyecto}', producido en TiluchiRecords Studio.",
            etiquetas=["musica", "videoclip", "karaoke", "tiluchirecords"],
            proveedor=proveedor,
        )
