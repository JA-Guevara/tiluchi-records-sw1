"""Pruebas puras de importación desde enlace (SSRF + puerto LSP) y canción de muestra (AYU-03)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

import pytest

from tiluchi.activos_multimedia.domain.entidades import ActivoMultimedia
from tiluchi.activos_multimedia.domain.puertos import ResultadoDescargaExterna
from tiluchi.activos_multimedia.domain.reglas import (
    generar_wav_muestra_musical,
    validar_url_externa,
)
from tiluchi.activos_multimedia.features.cargar_muestra.service import ServicioCargarMuestra
from tiluchi.activos_multimedia.features.importar_desde_enlace.service import (
    ServicioImportarDesdeEnlace,
)
from tiluchi.proyectos_estudio import api as proyectos_api
from tiluchi.shared.domain.enums import MediaAssetKind, MediaAssetStatus
from tiluchi.shared.domain.errores import ValidationError


class _RepoActivosMemoria:
    def __init__(self) -> None:
        self.items: dict[str, ActivoMultimedia] = {}

    def guardar(self, activo: ActivoMultimedia) -> ActivoMultimedia:
        self.items[activo.id] = activo
        return activo


class _AlmacenMemoria:
    def __init__(self) -> None:
        self.archivos: dict[str, bytes] = {}

    def guardar_bytes(self, clave: str, datos: bytes, tipo_mime: str) -> int:
        self.archivos[clave] = datos
        return len(datos)


class _RelojFijo:
    def ahora(self) -> datetime:
        return datetime(2026, 12, 21, 13, 30, tzinfo=timezone.utc)


class _MedidorFalso:
    def medir(self, contenido: bytes, tipo_mime: str) -> float:
        return 42.5


class _DescargadorFalso:
    def descargar(
        self, url: str, *, modo: Literal["audio", "video"], max_bytes: int
    ) -> ResultadoDescargaExterna:
        if modo == "video":
            return ResultadoDescargaExterna(
                contenido=b"fake-mp4-data",
                nombre_archivo="clip_demo.mp4",
                tipo_mime="video/mp4",
                titulo="Clip Demo",
                plataforma="vimeo",
            )
        return ResultadoDescargaExterna(
            contenido=b"fake-mp3-data",
            nombre_archivo="cancion_demo.mp3",
            tipo_mime="audio/mpeg",
            titulo="Canción Demo",
            plataforma="soundcloud",
        )


@pytest.mark.parametrize(
    "url_mala",
    [
        "http://127.0.0.1:8000/secret",
        "http://localhost/admin",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.5/internal.mp3",
        "http://192.168.1.10/song.wav",
        "http://[::1]/audio.mp3",
        "file:///etc/passwd",
        "https://user:pass@example.com/song.mp3",
        "http://servidor.local/audio.mp3",
    ],
)
def test_validar_url_externa_bloquea_ssrf_y_esquemas_inseguros(url_mala: str) -> None:
    with pytest.raises(ValidationError):
        validar_url_externa(url_mala)


def test_validar_url_externa_acepta_https_publica() -> None:
    assert (
        validar_url_externa("  https://soundcloud.com/artista/tema  ")
        == "https://soundcloud.com/artista/tema"
    )


def test_servicio_importar_desde_enlace_guarda_audio_y_video(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(proyectos_api, "verificar_propiedad", lambda proy_id, uid: None)
    repo = _RepoActivosMemoria()
    almacen = _AlmacenMemoria()
    srv = ServicioImportarDesdeEnlace(
        activos=repo,  # type: ignore[arg-type]
        almacenamiento=almacen,  # type: ignore[arg-type]
        descargador=_DescargadorFalso(),
        medidor=_MedidorFalso(),
        reloj=_RelojFijo(),
    )

    audio = srv.ejecutar(
        proyecto_id="p1",
        usuario_id="u1",
        url="https://soundcloud.com/artista/cancion",
        modo="audio",
        nombre_opcional="Mi tema favorito",
    )
    assert audio.tipo == MediaAssetKind.ORIGINAL_AUDIO
    assert audio.estado == MediaAssetStatus.READY
    assert audio.nombre_archivo == "Mi_tema_favorito.mp3"
    assert audio.duracion_segundos == 42.5
    assert audio.metadatos["plataforma"] == "soundcloud"

    video = srv.ejecutar(
        proyecto_id="p1",
        usuario_id="u1",
        url="https://vimeo.com/123456",
        modo="video",
    )
    assert video.tipo == MediaAssetKind.ORIGINAL_VIDEO
    assert video.nombre_archivo == "clip_demo.mp4"


def test_servicio_cargar_muestra_genera_wav_real(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(proyectos_api, "verificar_propiedad", lambda proy_id, uid: None)
    wav_bytes = generar_wav_muestra_musical(duracion_segundos=1.0)
    assert wav_bytes[:4] == b"RIFF"
    assert wav_bytes[8:12] == b"WAVE"

    repo = _RepoActivosMemoria()
    almacen = _AlmacenMemoria()
    srv = ServicioCargarMuestra(
        activos=repo,  # type: ignore[arg-type]
        almacenamiento=almacen,  # type: ignore[arg-type]
        reloj=_RelojFijo(),
    )
    muestra = srv.ejecutar(proyecto_id="p1", usuario_id="u1")
    assert muestra.tipo == MediaAssetKind.ORIGINAL_AUDIO
    assert muestra.nombre_archivo == "muestra_tiluchi_demo.wav"
    assert muestra.duracion_segundos == 12.0
    assert muestra.tamano_bytes and muestra.tamano_bytes > 100_000
    assert muestra.metadatos["muestra_demo"] is True
