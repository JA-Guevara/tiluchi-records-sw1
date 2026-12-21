"""Fachada pública de estudio_karaoke (Regla 4: solo funciones y DTO simples)."""

from __future__ import annotations

from tiluchi.estudio_karaoke.contenedor import construir_flujos
from tiluchi.estudio_karaoke.domain.entidades import EstiloKaraoke, SegmentoLetra
from tiluchi.estudio_karaoke.domain.subtitulos import generar_ass, generar_srt


def obtener_flujos_registrables() -> list[object]:
    """Devuelve los FlujoProceso del módulo para su registro OCP en config/contenedor.py."""
    return construir_flujos()


def construir_subtitulos_srt_desde_segmentos(segmentos_raw: list[dict[str, object]]) -> str:
    """Reutilizado de forma opcional por videoclip (RF-55) vía composición o fachada."""
    segs = [SegmentoLetra.desde_dict(s) for s in segmentos_raw]
    return generar_srt(segs, incluir_traduccion=False)


def construir_subtitulos_ass_desde_segmentos(segmentos_raw: list[dict[str, object]]) -> str:
    segs = [SegmentoLetra.desde_dict(s) for s in segmentos_raw]
    return generar_ass(segs, EstiloKaraoke(cuenta_regresiva=False))
