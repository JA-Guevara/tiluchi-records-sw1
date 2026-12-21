"""Caso de uso RF-34: exportar letra sincronizada en .lrc, .srt o .ass."""

from __future__ import annotations

from dataclasses import dataclass

from tiluchi.estudio_karaoke.domain.entidades import EstiloKaraoke, SegmentoLetra
from tiluchi.estudio_karaoke.domain.subtitulos import (
    generar_ass,
    generar_lrc,
    generar_srt,
)
from tiluchi.orquestacion_procesos import api as procesos_api
from tiluchi.shared.domain.enums import JobType
from tiluchi.shared.domain.errores import NotFoundError, ValidationError


@dataclass(frozen=True)
class SubtitulosExportados:
    proceso_id: str
    formato: str
    nombre_archivo: str
    contenido: str


class ServicioExportarSubtitulos:
    def ejecutar(
        self,
        *,
        proyecto_id: str,
        proceso_id: str,
        usuario_id: str,
        formato: str = "lrc",
    ) -> SubtitulosExportados:
        if formato not in {"lrc", "srt", "ass"}:
            raise ValidationError("Formato de subtítulos no soportado (usa lrc, srt o ass).")
        proceso = procesos_api.obtener_proceso(proceso_id, usuario_id=usuario_id)
        if proceso.proyecto_id != proyecto_id or proceso.tipo != JobType.GENERATE_KARAOKE:
            raise ValidationError("El proceso no corresponde a un karaoke de este proyecto.")

        segmentos_raw = proceso.estado_intermedio.get("segmentos") or []
        if not segmentos_raw:
            raise NotFoundError(
                "Aún no existen subtítulos generados para este proceso.",
                code="SUBTITLES_NOT_READY",
            )
        segmentos = [SegmentoLetra.desde_dict(s) for s in segmentos_raw if isinstance(s, dict)]
        estilo = EstiloKaraoke.desde_dict(proceso.entrada.get("estilo"))

        if formato == "lrc":
            contenido = generar_lrc(segmentos)
        elif formato == "srt":
            contenido = generar_srt(segmentos, incluir_traduccion=estilo.mostrar_traduccion)
        else:
            contenido = generar_ass(segmentos, estilo)

        return SubtitulosExportados(
            proceso_id=proceso.id,
            formato=formato,
            nombre_archivo=f"karaoke_{proceso.id[:8]}.{formato}",
            contenido=contenido,
        )
