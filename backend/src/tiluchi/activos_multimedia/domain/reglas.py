"""Reglas de validación puras para MIME, tamaño, extensión y duración (RF-20)."""

from __future__ import annotations

import io
import ipaddress
import math
import re
import struct
import wave
from urllib.parse import urlparse

from tiluchi.shared.domain.enums import MediaAssetKind
from tiluchi.shared.domain.errores import ValidationError

TIPOS_AUDIO = {
    MediaAssetKind.ORIGINAL_AUDIO,
    MediaAssetKind.INSTRUMENTAL_STEM,
    MediaAssetKind.VOCAL_STEM,
    MediaAssetKind.RECORDED_TAKE,
    MediaAssetKind.FINAL_MIX,
}

TIPOS_VIDEO = {
    MediaAssetKind.ORIGINAL_VIDEO,
    MediaAssetKind.FACE_SWAP_SOURCE_VIDEO,
    MediaAssetKind.FACE_SWAP_RESULT_VIDEO,
    MediaAssetKind.VIDEO_CLIP,
    MediaAssetKind.FINAL_VIDEOCLIP,
    MediaAssetKind.KARAOKE_VIDEO,
    MediaAssetKind.KARAOKE_PERFORMANCE_VIDEO,
}

TIPOS_IMAGEN = {
    MediaAssetKind.PROJECT_COVER_IMAGE,
    MediaAssetKind.FACE_SWAP_SOURCE_IMAGE,
    MediaAssetKind.FACE_SWAP_PREVIEW_IMAGE,
    MediaAssetKind.STORYBOARD_SCENE_IMAGE,
}

MIMES_AUDIO = {
    "audio/mpeg",
    "audio/mp3",
    "audio/wav",
    "audio/x-wav",
    "audio/wave",
    "audio/ogg",
    "audio/webm",
    "audio/mp4",
    "audio/aac",
    "audio/flac",
}

MIMES_VIDEO = {
    "video/mp4",
    "video/webm",
    "video/quicktime",
    "video/x-matroska",
    "video/mpeg",
}

MIMES_IMAGEN = {
    "image/jpeg",
    "image/jpg",
    "image/png",
    "image/webp",
}

_NOMBRE_SEGURO_RE = re.compile(r"[^a-zA-Z0-9._-]+")


def sanitizar_nombre_archivo(nombre: str) -> str:
    base = nombre.replace("\\", "/").split("/")[-1].strip()
    limpio = _NOMBRE_SEGURO_RE.sub("_", base)
    if not limpio or limpio in {".", ".."}:
        raise ValidationError("Nombre de archivo inválido.", code="INVALID_FILENAME")
    return limpio[:180]


def validar_mime_para_tipo(tipo: MediaAssetKind, tipo_mime: str) -> str:
    mime = tipo_mime.split(";")[0].strip().lower()
    if tipo == MediaAssetKind.RECORDED_TAKE:
        permitidos = MIMES_AUDIO | MIMES_VIDEO
    elif tipo in TIPOS_AUDIO:
        permitidos = MIMES_AUDIO
    elif tipo in TIPOS_VIDEO:
        permitidos = MIMES_VIDEO
    elif tipo in TIPOS_IMAGEN:
        permitidos = MIMES_IMAGEN
    else:
        permitidos = MIMES_AUDIO | MIMES_VIDEO | MIMES_IMAGEN

    if mime not in permitidos:
        raise ValidationError(
            f"Tipo MIME '{mime}' no permitido para {tipo.value}.",
            code="UNSUPPORTED_MEDIA_TYPE",
        )
    return mime


def validar_tamano_y_duracion(
    *,
    tamano_bytes: int | None,
    duracion_segundos: float | None,
    max_tamano_bytes: int,
    max_duracion_segundos: float,
) -> None:
    if tamano_bytes is None or tamano_bytes <= 0:
        raise ValidationError(
            "El archivo subido está vacío o no se pudo verificar su tamaño.",
            code="EMPTY_FILE",
        )
    if tamano_bytes > max_tamano_bytes:
        limite_mb = round(max_tamano_bytes / (1024 * 1024), 1)
        raise ValidationError(
            f"El archivo supera el tamaño máximo permitido ({limite_mb} MB).",
            code="FILE_TOO_LARGE",
        )
    if duracion_segundos is not None:
        if duracion_segundos <= 0:
            raise ValidationError("La duración debe ser mayor a cero.", code="INVALID_DURATION")
        if duracion_segundos > max_duracion_segundos:
            raise ValidationError(
                f"La duración ({duracion_segundos:.1f}s) supera el límite permitido "
                f"({max_duracion_segundos:.0f}s).",
                code="DURATION_EXCEEDED",
            )


def es_recortable(tipo: MediaAssetKind) -> bool:
    return tipo in TIPOS_AUDIO or tipo in TIPOS_VIDEO


def validar_rango_recorte(
    inicio_segundos: float,
    fin_segundos: float,
    duracion_total: float | None = None,
) -> None:
    if inicio_segundos < 0 or fin_segundos <= inicio_segundos:
        raise ValidationError(
            "El rango de recorte debe cumplir 0 <= inicio < fin.",
            code="INVALID_TRIM_RANGE",
        )
    if duracion_total is not None and fin_segundos > duracion_total + 0.5:
        raise ValidationError(
            f"El tiempo de fin ({fin_segundos}s) excede la duración ({duracion_total:.1f}s).",
            code="TRIM_OUT_OF_BOUNDS",
        )


_HOSTS_BLOQUEADOS = {
    "localhost",
    "localhost.localdomain",
    "metadata.google.internal",
    "metadata",
}


def validar_ip_publica(ip_texto: str) -> None:
    """Impide SSRF hacia loopback, redes privadas o metadata cloud (169.254.169.254)."""
    ip = ipaddress.ip_address(ip_texto)
    if (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    ):
        raise ValidationError(
            "El enlace apunta a una dirección de red privada o restringida.",
            code="URL_BLOCKED_SSRF",
        )


def validar_url_externa(url: str) -> str:
    """Valida esquema HTTP(S), longitud y bloquea destinos internos (SSRF) en dominio puro."""
    limpia = url.strip()
    if not limpia or len(limpia) > 2048:
        raise ValidationError(
            "Ingresa un enlace HTTP o HTTPS válido (máximo 2048 caracteres).",
            code="INVALID_URL",
        )
    partes = urlparse(limpia)
    if partes.scheme.lower() not in {"http", "https"}:
        raise ValidationError(
            "Solo se permiten enlaces que empiecen con http:// o https://.",
            code="UNSUPPORTED_URL_SCHEME",
        )
    if partes.username or partes.password:
        raise ValidationError(
            "El enlace no puede incluir usuario ni contraseña embebidos.",
            code="URL_CREDENTIALS_FORBIDDEN",
        )
    host = (partes.hostname or "").strip().lower().rstrip(".")
    if not host:
        raise ValidationError("El enlace no contiene un dominio válido.", code="INVALID_URL")
    if (
        host in _HOSTS_BLOQUEADOS
        or host.endswith(".local")
        or host.endswith(".localhost")
        or host.endswith(".internal")
    ):
        raise ValidationError(
            "No se permiten enlaces hacia servidores internos o locales.",
            code="URL_BLOCKED_SSRF",
        )
    try:
        validar_ip_publica(host)
    except ValueError:
        pass
    return limpia


def generar_wav_muestra_musical(duracion_segundos: float = 12.0, tasa: int = 22050) -> bytes:
    """Genera una pista armónica WAV de muestra (AYU-03) en Python puro, sin archivos externos."""
    total_muestras = int(duracion_segundos * tasa)
    # Progresión cálida de 4 acordes (Am - F - C - G) de 3 segundos cada uno
    acordes = [
        (220.0, 261.63, 329.63),
        (174.61, 220.0, 261.63),
        (261.63, 329.63, 392.0),
        (196.0, 246.94, 293.66),
    ]
    muestras = bytearray()
    for i in range(total_muestras):
        t = i / tasa
        idx_acorde = min(len(acordes) - 1, int(t // 3.0))
        t_local = t % 3.0
        # Envolvente suave + pulso rítmico cada 0.5 s (120 BPM)
        ataque = min(1.0, t_local / 0.08)
        caida = max(0.25, 1.0 - (t_local / 3.2) * 0.55)
        pulso = 0.78 + 0.22 * math.sin(2.0 * math.pi * 2.0 * t)
        f1, f2, f3 = acordes[idx_acorde]
        onda = (
            0.42 * math.sin(2.0 * math.pi * f1 * t)
            + 0.30 * math.sin(2.0 * math.pi * f2 * t)
            + 0.22 * math.sin(2.0 * math.pi * f3 * t)
            + 0.06 * math.sin(2.0 * math.pi * (f1 * 2.0) * t)
        )
        muestra = int(max(-1.0, min(1.0, onda * ataque * caida * pulso * 0.65)) * 32767)
        muestras.extend(struct.pack("<h", muestra))

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(tasa)
        wf.writeframes(bytes(muestras))
    return buf.getvalue()
