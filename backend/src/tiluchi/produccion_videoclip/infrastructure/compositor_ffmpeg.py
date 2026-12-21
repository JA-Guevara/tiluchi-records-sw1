"""Compositor FFmpeg para animaciones Ken Burns (zoom/paneo) y montaje final del videoclip."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from tiluchi.shared.domain.enums import EstiloMovimiento
from tiluchi.shared.domain.errores import ExternalGatewayError, ServiceUnavailableError
from tiluchi.shared.infrastructure.binarios_media import resolver_binario


class CompositorVideoclipFfmpeg:
    def __init__(self, binario: str | None = None) -> None:
        self._binario = resolver_binario("ffmpeg", binario)

    def _requerir(self) -> str:
        if not self._binario:
            raise ServiceUnavailableError(
                "FFmpeg no está disponible para animar o componer el videoclip.",
                code="FFMPEG_NOT_AVAILABLE",
            )
        return self._binario

    def animar_imagen_estatica(
        self,
        *,
        imagen_bytes: bytes,
        duracion_segundos: float,
        movimiento: EstiloMovimiento,
        ancho: int,
        alto: int,
    ) -> bytes:
        ffmpeg = self._requerir()
        fps = 24
        cuadros = max(24, int(round(duracion_segundos * fps)))
        with tempfile.TemporaryDirectory(prefix="tiluchi_clip_") as tmp:
            carpeta = Path(tmp)
            img = carpeta / "escena.png"
            out = carpeta / "clip.mp4"
            img.write_bytes(imagen_bytes)

            if movimiento == EstiloMovimiento.PANEO:
                vf = (
                    f"scale={int(ancho * 1.2)}:{alto}:force_original_aspect_ratio=increase,"
                    f"crop={ancho}:{alto}:x='(iw-ow)*t/{max(1.0, duracion_segundos):.2f}':y='(ih-oh)/2'"
                )
            else:
                vf = (
                    f"scale={ancho * 2}:{alto * 2},"
                    f"zoompan=z='min(zoom+0.0012,1.18)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
                    f"d={cuadros}:s={ancho}x{alto}:fps={fps}"
                )

            cmd = [
                ffmpeg,
                "-y",
                "-loop",
                "1",
                "-i",
                str(img),
                "-t",
                f"{duracion_segundos:.2f}",
                "-vf",
                vf,
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-pix_fmt",
                "yuv420p",
                str(out),
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            if proc.returncode != 0 or not out.exists():
                raise ExternalGatewayError(
                    f"FFmpeg falló al animar escena: {proc.stderr[-250:]}",
                    code="CLIP_ANIMATE_ERROR",
                )
            return out.read_bytes()

    def componer_videoclip(
        self,
        *,
        clips_bytes: list[bytes],
        audio_bytes: bytes,
        subtitulos_srt: str | None = None,
        ancho: int = 768,
        alto: int = 432,
    ) -> bytes:
        ffmpeg = self._requerir()
        with tempfile.TemporaryDirectory(prefix="tiluchi_compose_") as tmp:
            carpeta = Path(tmp)
            lista_path = carpeta / "clips.txt"
            lineas: list[str] = []
            for idx, contenido in enumerate(clips_bytes):
                clip_p = carpeta / f"clip_{idx:03d}.mp4"
                clip_p.write_bytes(contenido)
                ruta_segura = str(clip_p).replace("\\", "/").replace("'", "'\\''")
                lineas.append(f"file '{ruta_segura}'")
            lista_path.write_text("\n".join(lineas), encoding="utf-8")

            audio_path = carpeta / "audio_original.wav"
            audio_path.write_bytes(audio_bytes)
            salida = carpeta / "videoclip_final.mp4"

            vf_partes = [f"scale={ancho}:{alto}:force_original_aspect_ratio=decrease,pad={ancho}:{alto}:(ow-iw)/2:(oh-ih)/2"]
            if subtitulos_srt and subtitulos_srt.strip():
                srt_path = carpeta / "subtitulos.srt"
                srt_path.write_text(subtitulos_srt, encoding="utf-8")
                ruta_srt = str(srt_path).replace("\\", "/").replace(":", "\\:")
                vf_partes.append(f"subtitles='{ruta_srt}'")

            cmd = [
                ffmpeg,
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(lista_path),
                "-i",
                str(audio_path),
                "-vf",
                ",".join(vf_partes),
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-shortest",
                str(salida),
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
            if proc.returncode != 0 or not salida.exists():
                raise ExternalGatewayError(
                    f"FFmpeg falló al componer el videoclip: {proc.stderr[-300:]}",
                    code="VIDEOCLIP_COMPOSE_ERROR",
                )
            return salida.read_bytes()
