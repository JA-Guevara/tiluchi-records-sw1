"""Mide duracion y comprueba el tipo de stream sin confiar en el cliente (RF-20)."""

import json
import math
import subprocess
import tempfile
from pathlib import Path

from tiluchi.shared.domain.errores import ServiceUnavailableError, ValidationError
from tiluchi.shared.infrastructure.binarios_media import resolver_binario


class MedidorFfprobe:
    def __init__(self, binario: str | None = None) -> None:
        self._binario = resolver_binario("ffprobe", binario)

    def medir_ruta(self, ruta: str | Path, tipo_mime: str) -> float:
        """Mide duración directo sobre el archivo en disco sin copiar bytes a RAM."""
        if not self._binario:
            raise ServiceUnavailableError(
                "FFprobe no disponible para verificar el archivo.", code="FFPROBE_NOT_AVAILABLE"
            )
        return self._ejecutar_probe(Path(ruta), tipo_mime)

    def medir(self, contenido: bytes, tipo_mime: str) -> float:
        if not self._binario:
            raise ServiceUnavailableError(
                "FFprobe no disponible para verificar el archivo.", code="FFPROBE_NOT_AVAILABLE"
            )
        with tempfile.TemporaryDirectory(prefix="tiluchi_probe_") as tmp:
            ruta = Path(tmp) / "media"
            ruta.write_bytes(contenido)
            return self._ejecutar_probe(ruta, tipo_mime)

    def _ejecutar_probe(self, ruta: Path, tipo_mime: str) -> float:
        assert self._binario is not None
        try:
            proc = subprocess.run(
                [
                    self._binario,
                    "-v",
                    "error",
                    "-show_entries",
                    "format=duration:stream=codec_type,duration",
                    "-of",
                    "json",
                    str(ruta),
                ],
                capture_output=True,
                text=True,
                timeout=60,
            )
            if proc.returncode:
                raise ValueError("Archivo multimedia ilegible")
            info = json.loads(proc.stdout)
            tipo = tipo_mime.split("/")[0]
            streams = [x for x in info.get("streams", []) if x.get("codec_type") == tipo]
            if not streams:
                raise ValueError("Tipo de stream incorrecto")
            valores = [
                info.get("format", {}).get("duration"),
                *(x.get("duration") for x in streams),
            ]
            duraciones = [float(x) for x in valores if x not in (None, "N/A")]
            duracion = max(duraciones, default=0)
            if not math.isfinite(duracion) or duracion <= 0:
                # Grabaciones WebM de MediaRecorder pueden no contener duracion de cabecera.
                selector = "a:0" if tipo == "audio" else "v:0"
                paquetes = subprocess.run(
                    [
                        self._binario,
                        "-v",
                        "error",
                        "-select_streams",
                        selector,
                        "-show_packets",
                        "-show_entries",
                        "packet=pts_time,duration_time",
                        "-of",
                        "json",
                        str(ruta),
                    ],
                    capture_output=True,
                    text=True,
                    timeout=60,
                )
                if paquetes.returncode:
                    raise ValueError("No se pudieron leer los paquetes")
                finales = []
                for paquete in json.loads(paquetes.stdout).get("packets", []):
                    pts = paquete.get("pts_time")
                    if pts not in (None, "N/A"):
                        delta = paquete.get("duration_time")
                        finales.append(
                            float(pts) + (float(delta) if delta not in (None, "N/A") else 0)
                        )
                duracion = max(finales, default=0)
            if not math.isfinite(duracion) or duracion <= 0:
                raise ValueError("Duracion no valida")
            return duracion
        except (ValueError, TypeError, subprocess.TimeoutExpired) as exc:
            raise ValidationError(
                "No fue posible verificar el contenido multimedia.",
                code="INVALID_MEDIA_CONTENT",
            ) from exc
