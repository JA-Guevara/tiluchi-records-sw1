"""Adaptador FFmpeg para renderizado de video karaoke y mezcla de toma vocal (RF-25, RF-27, RF-31–RF-33)."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from tiluchi.estudio_karaoke.domain.entidades import EstiloKaraoke, OpcionesMezcla
from tiluchi.shared.domain.errores import ExternalGatewayError, ServiceUnavailableError
from tiluchi.shared.infrastructure.binarios_media import resolver_binario


class RenderizadorKaraokeFfmpeg:
    def __init__(self, binario: str | None = None) -> None:
        self._binario = resolver_binario("ffmpeg", binario)

    def _requerir_binario(self) -> str:
        if not self._binario:
            raise ServiceUnavailableError(
                "FFmpeg no está disponible en el servidor para renderizar karaoke.",
                code="FFMPEG_NOT_AVAILABLE",
            )
        return self._binario

    @staticmethod
    def _escapar_ruta_filtro(ruta: Path) -> str:
        return str(ruta).replace("\\", "/").replace(":", "\\:")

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
    ) -> bytes:
        ffmpeg = self._requerir_binario()
        with tempfile.TemporaryDirectory(prefix="tiluchi_karaoke_") as tmp:
            carpeta = Path(tmp)
            inst_path = carpeta / "instrumental.wav"
            ass_path = carpeta / "letras.ass"
            salida_path = carpeta / "karaoke.mp4"
            inst_path.write_bytes(instrumental_bytes)
            ass_path.write_text(subtitulos_ass, encoding="utf-8")

            audio_final = inst_path
            if voz_guia_bytes and volumen_voz_guia > 0.01:
                voz_path = carpeta / "voz_guia.wav"
                mezcla_path = carpeta / "audio_guia.wav"
                voz_path.write_bytes(voz_guia_bytes)
                cmd_mix = [
                    ffmpeg,
                    "-y",
                    "-i",
                    str(inst_path),
                    "-i",
                    str(voz_path),
                    "-filter_complex",
                    f"[0:a]volume=1.0[a0];[1:a]volume={volumen_voz_guia:.2f}[a1];"
                    "[a0][a1]amix=inputs=2:duration=longest:normalize=0[aout]",
                    "-map",
                    "[aout]",
                    str(mezcla_path),
                ]
                res_mix = subprocess.run(cmd_mix, capture_output=True, text=True, timeout=300)
                if res_mix.returncode == 0 and mezcla_path.exists():
                    audio_final = mezcla_path

            filtro_ass = f"ass='{self._escapar_ruta_filtro(ass_path)}'"
            color = estilo.color_fondo.lstrip("#") if estilo.color_fondo else "0F172A"
            if fondo_bytes and estilo.tipo_fondo == "imagen":
                ext = (fondo_extension or "png").lstrip(".")
                bg_path = carpeta / f"fondo.{ext}"
                bg_path.write_bytes(fondo_bytes)
                entrada_video = ["-loop", "1", "-i", str(bg_path)]
                vf = f"scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,{filtro_ass}"
            elif fondo_bytes and estilo.tipo_fondo == "video":
                ext = (fondo_extension or "mp4").lstrip(".")
                bg_path = carpeta / f"fondo.{ext}"
                bg_path.write_bytes(fondo_bytes)
                entrada_video = ["-stream_loop", "-1", "-i", str(bg_path)]
                vf = f"scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,{filtro_ass}"
            else:
                entrada_video = ["-f", "lavfi", "-i", f"color=c=0x{color}:s=1280x720:r=30"]
                vf = filtro_ass

            cmd = [
                ffmpeg,
                "-y",
                *entrada_video,
                "-i",
                str(audio_final),
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-vf",
                vf,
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
                str(salida_path),
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
            if proc.returncode != 0 or not salida_path.exists():
                raise ExternalGatewayError(
                    f"FFmpeg falló al renderizar el karaoke: {proc.stderr[-300:]}",
                    code="KARAOKE_RENDER_ERROR",
                )
            return salida_path.read_bytes()

    def mezclar_interpretacion(
        self,
        *,
        instrumental_bytes: bytes,
        toma_bytes: bytes,
        toma_es_video: bool,
        opciones: OpcionesMezcla,
    ) -> tuple[bytes, str]:
        ffmpeg = self._requerir_binario()
        with tempfile.TemporaryDirectory(prefix="tiluchi_mix_") as tmp:
            carpeta = Path(tmp)
            inst_path = carpeta / "instrumental.wav"
            toma_path = carpeta / ("toma.mp4" if toma_es_video else "toma.webm")
            inst_path.write_bytes(instrumental_bytes)
            toma_path.write_bytes(toma_bytes)

            desfase = opciones.desfase_ms
            if desfase > 0:
                filtro_toma = f"adelay={desfase}|{desfase},volume={opciones.volumen_voz:.2f}"
            elif desfase < 0:
                recorte = abs(desfase) / 1000.0
                filtro_toma = (
                    f"atrim=start={recorte:.3f},asetpts=PTS-STARTPTS,"
                    f"volume={opciones.volumen_voz:.2f}"
                )
            else:
                filtro_toma = f"volume={opciones.volumen_voz:.2f}"

            filtro_audio = (
                f"[0:a]volume={opciones.volumen_pista:.2f}[a0];"
                f"[1:a]{filtro_toma}[a1];"
                "[a0][a1]amix=inputs=2:duration=first:normalize=0[aout]"
            )

            if toma_es_video:
                salida = carpeta / "interpretacion.mp4"
                cmd = [
                    ffmpeg,
                    "-y",
                    "-i",
                    str(inst_path),
                    "-i",
                    str(toma_path),
                    "-filter_complex",
                    filtro_audio,
                    "-map",
                    "1:v:0",
                    "-map",
                    "[aout]",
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
                mime = "video/mp4"
            else:
                salida = carpeta / "mezcla_final.mp3"
                cmd = [
                    ffmpeg,
                    "-y",
                    "-i",
                    str(inst_path),
                    "-i",
                    str(toma_path),
                    "-filter_complex",
                    filtro_audio,
                    "-map",
                    "[aout]",
                    "-c:a",
                    "libmp3lame",
                    "-b:a",
                    "192k",
                    str(salida),
                ]
                mime = "audio/mpeg"

            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
            if proc.returncode != 0 or not salida.exists():
                raise ExternalGatewayError(
                    f"FFmpeg falló al mezclar la interpretación: {proc.stderr[-300:]}",
                    code="KARAOKE_MIX_ERROR",
                )
            return salida.read_bytes(), mime
