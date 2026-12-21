"""Reglas de validación puras para MIME, tamaño, extensión y duración (RF-20)."""

from __future__ import annotations

import re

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
