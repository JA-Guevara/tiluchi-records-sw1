"""Casos de uso y flujos RF-46–RF-56: análisis, guion, imágenes, animación y composición."""

from __future__ import annotations

from typing import Any

from tiluchi.activos_multimedia import api as activos_api
from tiluchi.produccion_videoclip.domain.puertos import (
    AnalizadorAudioPort,
)


class PasoAnalizarAudio:
    nombre = "analizar_audio"
    requiere_gpu = False
    duracion_estimada_segundos = 10

    def __init__(self, analizador: AnalizadorAudioPort) -> None:
        self._analizador = analizador

    def ejecutar(self, contexto: Any) -> None:
        contexto.verificar_cancelado()
        audio_id = str(contexto.entrada["audio_activo_id"])
        audio_dto, audio_bytes = activos_api.leer_bytes_activo(audio_id)

        contexto.reportar_progreso(30, "Analizando ritmo (BPM), energía y secciones del audio...")
        analisis = self._analizador.analizar(
            audio_dto.nombre_archivo,
            audio_bytes,
            duracion_conocida=audio_dto.duracion_segundos,
        )
        analisis_dict = analisis.a_dict()
        contexto.estado_intermedio["analisis_audio"] = analisis_dict
        contexto.resultado["analisis_audio"] = analisis_dict
        contexto.reportar_progreso(100, f"Audio analizado ({analisis.bpm:.0f} BPM).")
