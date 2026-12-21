"""Puertos segregados (ISP + DIP) de produccion_videoclip."""

from __future__ import annotations

from typing import Protocol

from tiluchi.produccion_videoclip.domain.entidades import (
    AnalisisAudio,
    EscenaGuion,
)
from tiluchi.shared.domain.enums import EstiloMovimiento


class AnalizadorAudioPort(Protocol):
    def analizar(
        self,
        nombre_archivo: str,
        audio_bytes: bytes,
        *,
        duracion_conocida: float | None = None,
    ) -> AnalisisAudio: ...


class GuionistaPort(Protocol):
    def proponer_escenas(
        self,
        *,
        idea: str,
        estilo_visual: str,
        analisis: AnalisisAudio,
        movimiento_defecto: EstiloMovimiento,
    ) -> list[EscenaGuion]: ...


class GeneradorImagenPort(Protocol):
    def generar(
        self,
        *,
        prompt: str,
        negative_prompt: str,
        ancho: int,
        alto: int,
        pasos: int = 24,
        semilla: int | None = None,
    ) -> tuple[bytes, int]: ...


class AnimadorEscenaPort(Protocol):
    def animar_con_svd(
        self,
        *,
        nombre_imagen: str,
        imagen_bytes: bytes,
        ancho: int,
        alto: int,
        cuadros: int = 24,
        fps: int = 12,
        semilla: int | None = None,
        prompt: str | None = None,
    ) -> bytes: ...


class CompositorVideoclipPort(Protocol):
    def animar_imagen_estatica(
        self,
        *,
        imagen_bytes: bytes,
        duracion_segundos: float,
        movimiento: EstiloMovimiento,
        ancho: int,
        alto: int,
        escena_indice: int = 0,
        bpm: float = 120.0,
        es_estribillo: bool = False,
    ) -> bytes: ...

    def adaptar_clip_animado(
        self,
        *,
        clip_bytes: bytes,
        duracion_segundos: float,
        ancho: int,
        alto: int,
        escena_indice: int = 0,
        bpm: float = 120.0,
        es_estribillo: bool = False,
    ) -> bytes: ...

    def componer_videoclip(
        self,
        *,
        clips_bytes: list[bytes],
        audio_bytes: bytes,
        subtitulos_srt: str | None = None,
        ancho: int = 768,
        alto: int = 432,
    ) -> bytes: ...
