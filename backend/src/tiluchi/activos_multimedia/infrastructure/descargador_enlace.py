"""Adaptador de infraestructura para descargar audio o vídeo desde enlaces externos (HTTP + yt-dlp)."""

from __future__ import annotations

import mimetypes
import shutil
import socket
import tempfile
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

import httpx

from tiluchi.activos_multimedia.domain.puertos import ResultadoDescargaExterna
from tiluchi.activos_multimedia.domain.reglas import (
    MIMES_AUDIO,
    MIMES_IMAGEN,
    MIMES_VIDEO,
    validar_ip_publica,
    validar_url_externa,
)
from tiluchi.shared.domain.errores import ServiceUnavailableError, ValidationError

_EXT_MIME: dict[str, str] = {
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
    ".ogg": "audio/ogg",
    ".m4a": "audio/mp4",
    ".aac": "audio/aac",
    ".flac": "audio/flac",
    ".mp4": "video/mp4",
    ".webm": "video/webm",
    ".mov": "video/quicktime",
    ".mkv": "video/x-matroska",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
}

_MIMES_SOPORTADOS = MIMES_AUDIO | MIMES_VIDEO | MIMES_IMAGEN


def _verificar_dns_publico(url: str) -> None:
    """Resuelve el host y valida que todas sus IPs sean públicas (evita DNS rebinding SSRF)."""
    host = (urlparse(url).hostname or "").strip().lower()
    if not host:
        raise ValidationError("El enlace no contiene un dominio válido.", code="INVALID_URL")
    try:
        registros = socket.getaddrinfo(host, None)
    except OSError as exc:
        raise ValidationError(
            "No se pudo resolver el dominio del enlace. Verifica que la URL esté bien escrita.",
            code="URL_DNS_ERROR",
        ) from exc
    for _, _, _, _, sockaddr in registros:
        ip_str = str(sockaddr[0]).split("%")[0]
        validar_ip_publica(ip_str)


class DescargadorExternoReal:
    """Descarga enlaces directos por HTTP y plataformas de vídeo/audio mediante yt-dlp."""

    def __init__(self, ffmpeg_path: str | None = None, timeout: float = 45.0) -> None:
        self._ffmpeg_path = ffmpeg_path or shutil.which("ffmpeg") or ""
        self._timeout = timeout

    def _intentar_descarga_directa(
        self, url: str, *, max_bytes: int
    ) -> ResultadoDescargaExterna | None:
        headers = {"User-Agent": "TiluchiRecords/1.0 (+https://tiluchirecords)"}
        try:
            with httpx.Client(
                follow_redirects=True,
                timeout=httpx.Timeout(self._timeout, connect=12.0),
                headers=headers,
            ) as client:
                with client.stream("GET", url) as resp:
                    if resp.status_code >= 400:
                        return None
                    url_final = str(resp.url)
                    validar_url_externa(url_final)
                    _verificar_dns_publico(url_final)

                    ct = (resp.headers.get("content-type") or "").split(";")[0].strip().lower()
                    ext = Path(urlparse(url_final).path).suffix.lower()
                    if ct not in _MIMES_SOPORTADOS:
                        if ext in _EXT_MIME and ct in {"", "application/octet-stream", "binary/octet-stream"}:
                            ct = _EXT_MIME[ext]
                        else:
                            return None

                    cl = resp.headers.get("content-length")
                    if cl and cl.isdigit() and int(cl) > max_bytes:
                        limite_mb = round(max_bytes / (1024 * 1024), 1)
                        raise ValidationError(
                            f"El archivo del enlace supera el límite permitido ({limite_mb} MB).",
                            code="FILE_TOO_LARGE",
                        )

                    chunks = bytearray()
                    for chunk in resp.iter_bytes(chunk_size=65536):
                        chunks.extend(chunk)
                        if len(chunks) > max_bytes:
                            limite_mb = round(max_bytes / (1024 * 1024), 1)
                            raise ValidationError(
                                f"El archivo del enlace supera el límite permitido ({limite_mb} MB).",
                                code="FILE_TOO_LARGE",
                            )
                    if not chunks:
                        raise ValidationError("El archivo del enlace está vacío.", code="EMPTY_FILE")

                    nombre_url = Path(urlparse(url_final).path).name
                    if not nombre_url or "." not in nombre_url:
                        ext_adivinada = mimetypes.guess_extension(ct) or (
                            ".mp3" if ct.startswith("audio/") else ".mp4"
                        )
                        nombre_url = f"importado{ext_adivinada}"
                    return ResultadoDescargaExterna(
                        contenido=bytes(chunks),
                        nombre_archivo=nombre_url,
                        tipo_mime=ct,
                        titulo=Path(nombre_url).stem,
                        plataforma="enlace_directo",
                    )
        except ValidationError:
            raise
        except httpx.HTTPError:
            return None

    def _descargar_con_ytdlp(
        self, url: str, *, modo: Literal["audio", "video"], max_bytes: int
    ) -> ResultadoDescargaExterna:
        try:
            import yt_dlp
        except ImportError as exc:
            raise ServiceUnavailableError(
                "El importador de plataformas (yt-dlp) no está instalado en este servidor.",
                code="YTDLP_NOT_INSTALLED",
            ) from exc

        ffmpeg_dir = str(Path(self._ffmpeg_path).parent) if self._ffmpeg_path else None
        with tempfile.TemporaryDirectory(prefix="tiluchi_link_") as tmpdir:
            salida_tmpl = str(Path(tmpdir) / "%(title).80s.%(ext)s")
            opciones: dict[str, object] = {
                "outtmpl": salida_tmpl,
                "noplaylist": True,
                "max_filesize": max_bytes,
                "socket_timeout": 25,
                "retries": 2,
                "quiet": True,
                "no_warnings": True,
                "restrictfilenames": True,
                "nocheckcertificate": False,
            }
            if ffmpeg_dir:
                opciones["ffmpeg_location"] = ffmpeg_dir

            if modo == "audio":
                opciones["format"] = "bestaudio/best"
                if ffmpeg_dir:
                    opciones["postprocessors"] = [
                        {
                            "key": "FFmpegExtractAudio",
                            "preferredcodec": "mp3",
                            "preferredquality": "192",
                        }
                    ]
            else:
                opciones["format"] = (
                    "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/"
                    "best[height<=720][ext=mp4]/best[ext=mp4]/best"
                )
                if ffmpeg_dir:
                    opciones["merge_output_format"] = "mp4"

            try:
                with yt_dlp.YoutubeDL(opciones) as ydl:  # type: ignore[arg-type]
                    info = ydl.extract_info(url, download=True)
            except Exception as exc:  # noqa: BLE001
                detalle = str(exc)
                bajo = detalle.lower()
                if "sign in to confirm" in bajo or "not a bot" in bajo or "cookies" in bajo:
                    raise ServiceUnavailableError(
                        "Esta plataforma bloqueó la descarga automática desde el servidor en la nube "
                        "(verificación anti-bot). Prueba con un enlace directo (.mp3/.mp4), Vimeo, "
                        "SoundCloud o Archive.org, o sube el archivo desde tu equipo.",
                        code="PLATFORM_BOT_BLOCKED",
                    ) from exc
                if "private" in bajo or "unavailable" in bajo or "removed" in bajo:
                    raise ValidationError(
                        "El vídeo o audio del enlace es privado o ya no está disponible.",
                        code="URL_MEDIA_UNAVAILABLE",
                    ) from exc
                if "larger than max-filesize" in bajo:
                    limite_mb = round(max_bytes / (1024 * 1024), 1)
                    raise ValidationError(
                        f"El contenido supera el tamaño máximo permitido ({limite_mb} MB).",
                        code="FILE_TOO_LARGE",
                    ) from exc
                raise ValidationError(
                    "No se pudo importar contenido multimedia desde ese enlace. "
                    "Verifica que sea un enlace público de audio o vídeo válido.",
                    code="URL_IMPORT_FAILED",
                ) from exc

            archivos = [
                p
                for p in Path(tmpdir).iterdir()
                if p.is_file() and not p.name.endswith(".part")
            ]
            if not archivos:
                raise ValidationError(
                    "No se obtuvo ningún archivo descargable desde ese enlace.",
                    code="URL_IMPORT_EMPTY",
                )
            archivo = max(archivos, key=lambda p: p.stat().st_size)
            tamano = archivo.stat().st_size
            if tamano <= 0:
                raise ValidationError("El archivo descargado está vacío.", code="EMPTY_FILE")
            if tamano > max_bytes:
                limite_mb = round(max_bytes / (1024 * 1024), 1)
                raise ValidationError(
                    f"El archivo descargado supera el límite permitido ({limite_mb} MB).",
                    code="FILE_TOO_LARGE",
                )

            ext = archivo.suffix.lower()
            mime = _EXT_MIME.get(ext) or (
                "audio/mpeg" if modo == "audio" else "video/mp4"
            )
            if mime == "video/webm" and modo == "audio":
                mime = "audio/webm"

            titulo = str(info.get("title") or archivo.stem) if isinstance(info, dict) else archivo.stem
            plataforma = (
                str(info.get("extractor_key") or info.get("extractor") or "plataforma").lower()
                if isinstance(info, dict)
                else "plataforma"
            )
            return ResultadoDescargaExterna(
                contenido=archivo.read_bytes(),
                nombre_archivo=archivo.name,
                tipo_mime=mime,
                titulo=titulo[:140],
                plataforma=plataforma[:40],
            )

    def descargar(
        self,
        url: str,
        *,
        modo: Literal["audio", "video"],
        max_bytes: int,
    ) -> ResultadoDescargaExterna:
        url_limpia = validar_url_externa(url)
        _verificar_dns_publico(url_limpia)
        directo = self._intentar_descarga_directa(url_limpia, max_bytes=max_bytes)
        if directo is not None:
            return directo
        return self._descargar_con_ytdlp(url_limpia, modo=modo, max_bytes=max_bytes)
