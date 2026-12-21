"""Adaptador FFmpeg para vista previa de un fotograma (RF-40) y marca visible/metadatos IA (RF-44)."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from tiluchi.shared.domain.errores import ExternalGatewayError, ServiceUnavailableError
from tiluchi.shared.infrastructure.binarios_media import resolver_binario


class ProcesadorVideoFacialFfmpeg:
    def __init__(self, binario: str | None = None) -> None:
        self._binario = resolver_binario("ffmpeg", binario)

    def _requerir(self) -> str:
        if not self._binario:
            raise ServiceUnavailableError(
                "FFmpeg no está disponible para procesar vista previa o marca de agua IA.",
                code="FFMPEG_NOT_AVAILABLE",
            )
        return self._binario

    def extraer_fotograma_video(self, video_bytes: bytes, *, frame_indice: int = 0) -> bytes:
        ffmpeg = self._requerir()
        with tempfile.TemporaryDirectory(prefix="tiluchi_frame_") as tmp:
            carpeta = Path(tmp)
            video_path = carpeta / "video.mp4"
            frame_path = carpeta / "frame.jpg"
            video_path.write_bytes(video_bytes)
            cmd = [
                ffmpeg,
                "-y",
                "-i",
                str(video_path),
                "-vf",
                f"select=eq(n\\,{max(0, frame_indice)})",
                "-vframes",
                "1",
                str(frame_path),
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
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
