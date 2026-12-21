"""RF-46: decodificacion real de audio y analisis musical con estimaciones identificadas."""

from __future__ import annotations

import io
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np

from tiluchi.produccion_videoclip.domain.entidades import AnalisisAudio, SeccionAudio
from tiluchi.shared.domain.errores import ServiceUnavailableError, ValidationError
from tiluchi.shared.infrastructure.binarios_media import resolver_binario


class AnalizadorAudioLocal:
    def __init__(self, binario: str | None = None) -> None:
        self._binario = resolver_binario("ffmpeg", binario)

    def _decodificar(self, audio: bytes) -> tuple[np.ndarray, int]:
        try:
            with wave.open(io.BytesIO(audio), "rb") as w:
                if w.getsampwidth() == 2:
                    y = (
                        np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float32)
                        / 32768
                    )
                    return y.reshape(-1, w.getnchannels()).mean(axis=1), w.getframerate()
        except (wave.Error, EOFError, ValueError):
            pass
        if not self._binario:
            raise ServiceUnavailableError(
                "FFmpeg requerido para decodificar este audio.", code="FFMPEG_NOT_AVAILABLE"
            )
        with tempfile.TemporaryDirectory(prefix="tiluchi_audio_") as tmp:
            entrada = Path(tmp) / "audio"
            entrada.write_bytes(audio)
            res = subprocess.run(
                [
                    self._binario,
                    "-v",
                    "error",
                    "-i",
                    str(entrada),
                    "-vn",
                    "-ac",
                    "1",
                    "-ar",
                    "22050",
                    "-f",
                    "f32le",
                    "pipe:1",
                ],
                capture_output=True,
                timeout=120,
            )
            if res.returncode or not res.stdout:
                raise ValidationError("No se pudo decodificar el audio.", code="INVALID_AUDIO")
            return np.frombuffer(res.stdout, dtype="<f4"), 22050

    @staticmethod
    def _ritmo_estimado(y: np.ndarray, sr: int) -> tuple[float, np.ndarray]:
        paso = max(1, int(sr * 0.02))
        n = len(y) // paso
        rms = (
            np.sqrt(np.mean(y[: n * paso].reshape(n, paso) ** 2, axis=1)) if n else np.array([0.0])
        )
        envolvente = np.maximum(0, np.diff(rms, prepend=rms[0]))
        if len(envolvente) < 100 or np.std(envolvente) < 1e-5:
            return 0.0, rms
        envolvente = envolvente - np.mean(envolvente)
        minimo, maximo = int(60 / (200 * 0.02)), int(60 / (60 * 0.02))
        atrasos = range(minimo, min(maximo + 1, len(envolvente) // 2))
        correlaciones = [
            float(np.dot(envolvente[i:], envolvente[:-i])) / (len(envolvente) - i) for i in atrasos
        ]
        if not correlaciones or max(correlaciones) <= 0:
            return 0.0, rms
        return 60 / (list(atrasos)[int(np.argmax(correlaciones))] * 0.02), rms

    def analizar(
        self, nombre_archivo: str, audio_bytes: bytes, *, duracion_conocida: float | None = None
    ) -> AnalisisAudio:
        y, sr = self._decodificar(audio_bytes)
        if not len(y) or not sr or not np.isfinite(y).all():
            raise ValidationError("Audio vacio o invalido.", code="INVALID_AUDIO")
        duracion = len(y) / sr
        metodo = "librosa"
        try:
            import librosa

            tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
            bpm = float(np.atleast_1d(tempo)[0])
            rms = librosa.feature.rms(y=y)[0]
        except (ImportError, ValueError, RuntimeError):
            metodo = "estimacion_numpy"
            bpm, rms = self._ritmo_estimado(y, sr)
        energia = float(np.sqrt(np.mean(y**2)))
        n = max(1, min(16, round(duracion / 7)))
        bloques = np.array_split(rms, n)
        energias_sec = [float(np.mean(bloque)) if len(bloque) else energia for bloque in bloques]
        umbral_estribillo = (
            float(np.percentile(energias_sec, 65)) * 0.99 if len(energias_sec) >= 3 else energia * 1.15
        )
        tiene_contraste = max(energias_sec, default=0.0) > min(energias_sec, default=0.0) * 1.05
        secciones = [
            SeccionAudio(
                etiqueta=f"Seccion {i + 1}",
                inicio=i * duracion / n,
                fin=(i + 1) * duracion / n,
                energia=e_sec,
                es_estribillo=(
                    tiene_contraste
                    and 0 < i < n - 1
                    and e_sec >= max(energia * 1.04, umbral_estribillo)
                ),
            )
            for i, e_sec in enumerate(energias_sec)
        ]
        return AnalisisAudio(
            duracion_segundos=duracion,
            bpm=bpm,
            energia_promedio=energia,
            secciones=secciones,
            metodo=metodo,
            secciones_estimadas=True,
        )
