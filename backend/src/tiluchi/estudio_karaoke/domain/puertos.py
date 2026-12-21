"""Puertos segregados (ISP + DIP) del módulo estudio_karaoke."""

from __future__ import annotations

from typing import Protocol

from tiluchi.estudio_karaoke.domain.entidades import (
    EstiloKaraoke,
    OpcionesMezcla,
    PistasSeparadas,
    ResultadoTranscripcion,
)


class SeparadorVozPort(Protocol):
    def separar(
        self,
        nombre_archivo: str,
        audio_bytes: bytes,
        *,
        modelo: str = "roformer",
    ) -> PistasSeparadas: ...


class TranscriptorPort(Protocol):
    def transcribir(
        self,
        nombre_archivo: str,
        audio_bytes: bytes,
        *,
        idioma: str | None = None,
        traducir: bool = False,
    ) -> ResultadoTranscripcion: ...


class RenderizadorKaraokePort(Protocol):
    def renderizar_video_karaoke(
        self,
        *,
        instrumental_bytes: bytes,
        subtitulos_ass: str,
        estilo: EstiloKaraoke,
        voz_guia_bytes: bytes | None = None,
        volumen_voz_guia: float = 0.0,
        fondo_bytes: bytes | None = None,
        fondo_extension: str | None = None,
    ) -> bytes: ...

    def mezclar_interpretacion(
        self,
        *,
        instrumental_bytes: bytes,
        toma_bytes: bytes,
        toma_es_video: bool,
        opciones: OpcionesMezcla,
    ) -> tuple[bytes, str]: ...
