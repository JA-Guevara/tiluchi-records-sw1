"""Adaptador de recorte de audio/video (RF-22) con FFmpeg y respaldo WAV puro."""

from __future__ import annotations

import io
import subprocess
import tempfile
import wave
from pathlib import Path

from tiluchi.shared.domain.errores import ServiceUnavailableError, ValidationError
from tiluchi.shared.infrastructure.binarios_media import resolver_binario


class RecortadorFfmpeg:
    """Recorta audio o video usando FFmpeg; para WAV dispone de respaldo nativo sin binarios."""

    def __init__(self, binario: str | None = None) -> None:
        self._binario = resolver_binario("ffmpeg", binario)

    def recortar(
        self,
        contenido: bytes,
        *,
        extension: str,
        inicio_segundos: float,
        fin_segundos: float,
    ) -> tuple[bytes, float]:
        duracion = max(0.1, round(fin_segundos - inicio_segundos, 3))
        ext = extension.lower().lstrip(".") or "bin"

        if self._binario:
            return self._recortar_con_ffmpeg(
                contenido, ext=ext, inicio=inicio_segundos, duracion=duracion
            )

        if ext == "wav":
            return self._recortar_wav_puro(contenido, inicio=inicio_segundos, fin=fin_segundos)

        raise ServiceUnavailableError(
            "FFmpeg no está instalado en este equipo para recortar este formato.",
            code="FFMPEG_NOT_AVAILABLE",
        )

    def _recortar_con_ffmpeg(
        self, contenido: bytes, *, ext: str, inicio: float, duracion: float
    ) -> tuple[bytes, float]:
        with tempfile.TemporaryDirectory(prefix="tiluchi_trim_") as tmp:
            entrada = Path(tmp) / f"entrada.{ext}"
            salida = Path(tmp) / f"salida.{ext}"
            entrada.write_bytes(contenido)
            cmd = [
                str(self._binario),
                "-y",
                "-i",
                str(entrada),
                # -ss/-t después de -i: con -c copy, antes de -i algunas versiones (4.x) dejan el WAV vacío.
                "-ss",
                f"{inicio:.3f}",
                "-t",
                f"{duracion:.3f}",
                "-c",
                "copy",
                str(salida),
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            if proc.returncode != 0 or not salida.exists():
                raise ValidationError(
                    f"No se pudo recortar el archivo multimedia: {proc.stderr[-300:]}",
                    code="MEDIA_TRIM_FAILED",
                )
            return salida.read_bytes(), duracion

    @staticmethod
    def _recortar_wav_puro(contenido: bytes, *, inicio: float, fin: float) -> tuple[bytes, float]:
        try:
            with wave.open(io.BytesIO(contenido), "rb") as lector:
                params = lector.getparams()
                rate = params.framerate
                total_frames = params.nframes
                frame_ini = min(total_frames, max(0, int(inicio * rate)))
                frame_fin = min(total_frames, max(frame_ini + 1, int(fin * rate)))
                lector.setpos(frame_ini)
                datos = lector.readframes(frame_fin - frame_ini)
            salida = io.BytesIO()
            with wave.open(salida, "wb") as escritor:
                escritor.setparams(params)
                escritor.writeframes(datos)
            duracion_real = round((frame_fin - frame_ini) / float(rate), 3)
            return salida.getvalue(), duracion_real
        except wave.Error as exc:
            raise ValidationError("Archivo WAV inválido para recorte.", code="INVALID_WAV") from exc
