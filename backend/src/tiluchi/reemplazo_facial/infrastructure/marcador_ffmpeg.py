"""Adaptador FFmpeg para vista previa de un fotograma (RF-40) y marca visible/metadatos IA (RF-44)."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from tiluchi.shared.domain.errores import ExternalGatewayError, ServiceUnavailableError
from tiluchi.shared.infrastructure.binarios_media import resolver_binario


class ProcesadorVideoFacialFfmpeg:
    def __init__(self, binario: str | None = None, ffprobe: str | None = None) -> None:
        self._binario = resolver_binario("ffmpeg", binario)
        self._ffprobe = resolver_binario("ffprobe", ffprobe)

    def _requerir(self) -> str:
        if not self._binario:
            raise ServiceUnavailableError(
                "FFmpeg no está disponible para procesar vista previa o marca de agua IA.",
                code="FFMPEG_NOT_AVAILABLE",
            )
        return self._binario

    def _medir_fps_y_duracion(self, video_path: Path) -> tuple[float, float]:
        if not self._ffprobe:
            return 0.0, 0.0
        proc = subprocess.run(
            [
                self._ffprobe,
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=avg_frame_rate,r_frame_rate:format=duration",
                "-of",
                "default=noprint_wrappers=1",
                str(video_path),
            ],
            capture_output=True,
            text=True,
            timeout=20,
        )
        if proc.returncode != 0:
            return 0.0, 0.0
        fps = 0.0
        duracion = 0.0
        for linea in proc.stdout.splitlines():
            if "=" not in linea:
                continue
            clave, valor = linea.split("=", 1)
            valor = valor.strip()
            if clave in {"avg_frame_rate", "r_frame_rate"} and fps <= 0.0 and "/" in valor:
                num, den = valor.split("/", 1)
                if num.isdigit() and den.isdigit() and int(den) > 0:
                    fps = int(num) / int(den)
            elif clave == "duration":
                try:
                    duracion = float(valor)
                except ValueError:
                    pass
        return fps, duracion

    def extraer_fotograma_video(self, video_bytes: bytes, *, frame_indice: int = 0) -> bytes:
        ffmpeg = self._requerir()
        with tempfile.TemporaryDirectory(prefix="tiluchi_frame_") as tmp:
            carpeta = Path(tmp)
            video_path = carpeta / "video.mp4"
            frame_path = carpeta / "frame.jpg"
            video_path.write_bytes(video_bytes)

            objetivo = max(0, int(frame_indice))
            fps, duracion = self._medir_fps_y_duracion(video_path)
            if objetivo > 0 and fps > 0:
                tiempo = objetivo / fps
                if duracion > 0.2 and tiempo >= duracion:
                    tiempo = max(0.0, duracion - 0.1)
                cmd = [
                    ffmpeg,
                    "-y",
                    "-ss",
                    f"{tiempo:.3f}",
                    "-i",
                    str(video_path),
                    "-frames:v",
                    "1",
                    "-q:v",
                    "2",
                    str(frame_path),
                ]
            else:
                cmd = [
                    ffmpeg,
                    "-y",
                    "-i",
                    str(video_path),
                    "-vf",
                    f"select=eq(n\\,{objetivo})",
                    "-frames:v",
                    "1",
                    "-q:v",
                    "2",
                    str(frame_path),
                ]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            if (proc.returncode != 0 or not frame_path.exists()) and objetivo > 0:
                # Respaldo al primer fotograma si el índice excede el vídeo.
                fallback = [ffmpeg, "-y", "-i", str(video_path), "-frames:v", "1", "-q:v", "2", str(frame_path)]
                proc = subprocess.run(fallback, capture_output=True, text=True, timeout=60)
            if proc.returncode != 0 or not frame_path.exists():
                raise ExternalGatewayError(
                    f"No se pudo extraer el fotograma {frame_indice}: {proc.stderr[-250:]}",
                    code="FRAME_EXTRACT_ERROR",
                )
            return frame_path.read_bytes()

    def aplicar_marca_agua_ia(
        self, video_bytes: bytes, *, etiqueta: str = "Generado con IA"
    ) -> bytes:
        ffmpeg = self._requerir()
        with tempfile.TemporaryDirectory(prefix="tiluchi_wm_") as tmp:
            carpeta = Path(tmp)
            entrada = carpeta / "entrada.mp4"
            salida = carpeta / "marcado.mp4"
            entrada.write_bytes(video_bytes)
            texto_seguro = etiqueta.replace(":", "\\:").replace("'", "")
            vf = (
                f"drawtext=text='{texto_seguro}':x=w-tw-20:y=h-th-20:"
                "fontsize=22:fontcolor=white@0.85:box=1:boxcolor=black@0.45:boxborderw=6"
            )
            cmd = [
                ffmpeg,
                "-y",
                "-i",
                str(entrada),
                "-vf",
                vf,
                "-metadata",
                f"comment={etiqueta} - TiluchiRecords",
                "-metadata",
                "ai_generated=true",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "copy",
                str(salida),
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
            if proc.returncode != 0 or not salida.exists():
                raise ExternalGatewayError(
                    f"No se pudo aplicar la marca de agua IA: {proc.stderr[-250:]}",
                    code="AI_WATERMARK_ERROR",
                )
            return salida.read_bytes()
