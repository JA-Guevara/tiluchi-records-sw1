"""Compositor FFmpeg dinámico: cámara Ken Burns variada, pulso al ritmo (BPM), bucles IA y xfade."""

from __future__ import annotations

import math
import subprocess
import tempfile
from pathlib import Path

from tiluchi.shared.domain.enums import EstiloMovimiento
from tiluchi.shared.domain.errores import ExternalGatewayError, ServiceUnavailableError
from tiluchi.shared.infrastructure.binarios_media import resolver_binario

_TRANSICIONES_XFADE = ("fade", "smoothleft", "dissolve", "smoothright", "circleopen")


class CompositorVideoclipFfmpeg:
    def __init__(self, binario: str | None = None, ffprobe: str | None = None) -> None:
        self._binario = resolver_binario("ffmpeg", binario)
        self._ffprobe = resolver_binario("ffprobe", ffprobe)

    def _requerir(self) -> str:
        if not self._binario:
            raise ServiceUnavailableError(
                "FFmpeg no está disponible para animar o componer el videoclip.",
                code="FFMPEG_NOT_AVAILABLE",
            )
        return self._binario

    @staticmethod
    def _filtro_pulso_ritmo(bpm: float, es_estribillo: bool) -> str:
        """Pulso sutil de luz/color sincronizado al BPM (más marcado en el estribillo)."""
        freq = max(0.8, min(3.5, (bpm or 120.0) / 60.0))
        amplitud = 0.045 if es_estribillo else 0.022
        sat = 1.12 if es_estribillo else 1.04
        expr_brillo = f"{amplitud:.3f}*sin(2*{math.pi:.4f}*{freq:.3f}*t)"
        return f"eq=brightness='{expr_brillo}':saturation={sat:.2f}:eval=frame,vignette=angle=PI/6"

    def _duracion_clip(self, clip_path: Path) -> float:
        if not self._ffprobe:
            return 0.0
        proc = subprocess.run(
            [
                self._ffprobe,
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                str(clip_path),
            ],
            capture_output=True,
            text=True,
            timeout=20,
        )
        if proc.returncode != 0:
            return 0.0
        try:
            return float(proc.stdout.strip())
        except ValueError:
            return 0.0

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
    ) -> bytes:
        ffmpeg = self._requerir()
        fps = 24
        dur = max(1.0, float(duracion_segundos))
        cuadros = max(24, int(round(dur * fps)))
        with tempfile.TemporaryDirectory(prefix="tiluchi_clip_") as tmp:
            carpeta = Path(tmp)
            img = carpeta / "escena.png"
            out = carpeta / "clip.mp4"
            img.write_bytes(imagen_bytes)

            denom = max(1, cuadros - 1)
            variante = escena_indice % 4
            if movimiento == EstiloMovimiento.PANEO:
                margen_w = int(ancho * 1.22)
                if escena_indice % 2 == 0:
                    expr_x = f"(iw-ow)*t/{dur:.2f}"
                else:
                    expr_x = f"(iw-ow)*(1-t/{dur:.2f})"
                vf_base = (
                    f"scale={margen_w}:{alto}:force_original_aspect_ratio=increase,"
                    f"crop={ancho}:{alto}:x='{expr_x}':y='(ih-oh)/2'"
                )
            elif variante == 1:
                # Alejamiento suave desde 1.20x hasta 1.0x
                vf_base = (
                    f"scale={ancho * 2}:{alto * 2}:force_original_aspect_ratio=increase,"
                    f"crop={ancho * 2}:{alto * 2},"
                    f"zoompan=z='1.20-0.20*on/{denom}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
                    f"d={cuadros}:s={ancho}x{alto}:fps={fps}"
                )
            elif variante == 2:
                # Paneo diagonal con zoom progresivo
                vf_base = (
                    f"scale={ancho * 2}:{alto * 2}:force_original_aspect_ratio=increase,"
                    f"crop={ancho * 2}:{alto * 2},"
                    f"zoompan=z='1.04+0.14*on/{denom}':x='(iw-iw/zoom)*on/{denom}':y='(ih-ih/zoom)*0.4':"
                    f"d={cuadros}:s={ancho}x{alto}:fps={fps}"
                )
            elif variante == 3:
                # Paneo inverso + zoom sutil
                vf_base = (
                    f"scale={ancho * 2}:{alto * 2}:force_original_aspect_ratio=increase,"
                    f"crop={ancho * 2}:{alto * 2},"
                    f"zoompan=z='1.06+0.12*on/{denom}':x='(iw-iw/zoom)*(1-on/{denom})':y='(ih-ih/zoom)*0.5':"
                    f"d={cuadros}:s={ancho}x{alto}:fps={fps}"
                )
            else:
                # Acercamiento cinematográfico sostenido sin congelarse a mitad de escena
                vf_base = (
                    f"scale={ancho * 2}:{alto * 2}:force_original_aspect_ratio=increase,"
                    f"crop={ancho * 2}:{alto * 2},"
                    f"zoompan=z='1.0+0.20*on/{denom}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
                    f"d={cuadros}:s={ancho}x{alto}:fps={fps}"
                )

            pulso = self._filtro_pulso_ritmo(bpm, es_estribillo)
            vf = f"{vf_base},{pulso}"
            cmd = [
                ffmpeg,
                "-y",
                "-loop",
                "1",
                "-i",
                str(img),
                "-t",
                f"{dur:.2f}",
                "-vf",
                vf,
                "-r",
                str(fps),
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
    ) -> bytes:
        """Extiende un clip IA mediante bucle ida-y-vuelta continuo + pulso al ritmo hasta cubrir la escena."""
        ffmpeg = self._requerir()
        fps = 24
        dur = max(1.0, float(duracion_segundos))
        with tempfile.TemporaryDirectory(prefix="tiluchi_ia_clip_") as tmp:
            carpeta = Path(tmp)
            entrada = carpeta / "ia_base.mp4"
            bucle = carpeta / "bucle.mp4"
            salida = carpeta / "clip.mp4"
            entrada.write_bytes(clip_bytes)

            # Creamos un boomerang suave [ida + vuelta] para que el movimiento nunca salte al repetirse.
            cmd_bucle = [
                ffmpeg,
                "-y",
                "-i",
                str(entrada),
                "-filter_complex",
                "[0:v]fps=24,scale="
                f"{ancho}:{alto}:force_original_aspect_ratio=increase,crop={ancho}:{alto}[f];"
                "[f]split[f1][f2];[f2]reverse[rev];[f1][rev]concat=n=2:v=1:a=0[v]",
                "-map",
                "[v]",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-pix_fmt",
                "yuv420p",
                str(bucle),
            ]
            proc_bucle = subprocess.run(cmd_bucle, capture_output=True, text=True, timeout=300)
            fuente = bucle if (proc_bucle.returncode == 0 and bucle.exists()) else entrada

            pulso = self._filtro_pulso_ritmo(bpm, es_estribillo)
            vf = (
                f"fps={fps},scale={ancho}:{alto}:force_original_aspect_ratio=increase,"
                f"crop={ancho}:{alto},{pulso}"
            )
            cmd = [
                ffmpeg,
                "-y",
                "-stream_loop",
                "-1",
                "-i",
                str(fuente),
                "-t",
                f"{dur:.2f}",
                "-vf",
                vf,
                "-r",
                str(fps),
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-pix_fmt",
                "yuv420p",
                str(salida),
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            if proc.returncode != 0 or not salida.exists():
                raise ExternalGatewayError(
                    f"FFmpeg falló al adaptar el clip IA: {proc.stderr[-250:]}",
                    code="CLIP_ADAPT_ERROR",
                )
            return salida.read_bytes()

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
            clip_paths: list[Path] = []
            for idx, contenido in enumerate(clips_bytes):
                clip_p = carpeta / f"clip_{idx:03d}.mp4"
                clip_p.write_bytes(contenido)
                clip_paths.append(clip_p)

            audio_path = carpeta / "audio_original.wav"
            audio_path.write_bytes(audio_bytes)
            salida = carpeta / "videoclip_final.mp4"

            duraciones = [self._duracion_clip(p) for p in clip_paths]
            usar_xfade = len(clip_paths) >= 2 and all(d >= 0.9 for d in duraciones)

            filtro_sub = ""
            if subtitulos_srt and subtitulos_srt.strip():
                srt_path = carpeta / "subtitulos.srt"
                srt_path.write_text(subtitulos_srt, encoding="utf-8")
                ruta_srt = str(srt_path).replace("\\", "/").replace(":", "\\:")
                filtro_sub = f",subtitles='{ruta_srt}'"

            if usar_xfade:
                trans_dur = 0.35
                cmd = [ffmpeg, "-y"]
                for p in clip_paths:
                    cmd.extend(["-i", str(p)])
                idx_audio = len(clip_paths)
                cmd.extend(["-i", str(audio_path)])

                filtros: list[str] = []
                for idx in range(len(clip_paths)):
                    filtros.append(
                        f"[{idx}:v]fps=24,scale={ancho}:{alto}:force_original_aspect_ratio=decrease,"
                        f"pad={ancho}:{alto}:(ow-iw)/2:(oh-ih)/2,setsar=1[v{idx}]"
                    )
                prev = "[v0]"
                acum = duraciones[0]
                for idx in range(1, len(clip_paths)):
                    offset = max(0.0, acum - trans_dur)
                    nombre_out = f"[vx{idx}]"
                    trans = _TRANSICIONES_XFADE[(idx - 1) % len(_TRANSICIONES_XFADE)]
                    filtros.append(
                        f"{prev}[v{idx}]xfade=transition={trans}:duration={trans_dur:.2f}:offset={offset:.3f}{nombre_out}"
                    )
                    prev = nombre_out
                    acum = offset + duraciones[idx]

                if filtro_sub:
                    filtros.append(f"{prev}null{filtro_sub}[vfinal]")
                    mapa_video = "[vfinal]"
                else:
                    mapa_video = prev

                cmd.extend(
                    [
                        "-filter_complex",
                        ";".join(filtros),
                        "-map",
                        mapa_video,
                        "-map",
                        f"{idx_audio}:a:0",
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
                        "-movflags",
                        "+faststart",
                        "-shortest",
                        str(salida),
                    ]
                )
            else:
                lista_path = carpeta / "clips.txt"
                lineas = [
                    f"file '{str(p).replace(chr(92), '/').replace(chr(39), chr(39) + chr(92) + chr(39) + chr(39))}'"
                    for p in clip_paths
                ]
                lista_path.write_text("\n".join(lineas), encoding="utf-8")
                vf_base = (
                    f"scale={ancho}:{alto}:force_original_aspect_ratio=decrease,"
                    f"pad={ancho}:{alto}:(ow-iw)/2:(oh-ih)/2{filtro_sub}"
                )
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
                    vf_base,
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
                    "-movflags",
                    "+faststart",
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
