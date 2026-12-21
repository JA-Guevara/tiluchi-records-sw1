"""Pruebas unitarias puras de activos_multimedia (MIME, tamaño, duración y recorte)."""

from __future__ import annotations

import pytest

from tiluchi.activos_multimedia.domain.entidades import LimitesActivoUsuario
from tiluchi.activos_multimedia.domain.reglas import (
    es_recortable,
    sanitizar_nombre_archivo,
    validar_mime_para_tipo,
    validar_rango_recorte,
    validar_tamano_y_duracion,
)
from tiluchi.shared.domain.enums import MediaAssetKind
from tiluchi.shared.domain.errores import ValidationError


def test_sanitizar_nombre_y_recortabilidad() -> None:
    assert sanitizar_nombre_archivo("../../pista final (1).wav") == "pista_final_1_.wav"
    assert es_recortable(MediaAssetKind.ORIGINAL_AUDIO) is True
    assert es_recortable(MediaAssetKind.ORIGINAL_VIDEO) is True
    assert es_recortable(MediaAssetKind.PROJECT_COVER_IMAGE) is False


def test_mime_por_categoria_y_toma_grabada() -> None:
    assert validar_mime_para_tipo(MediaAssetKind.RECORDED_TAKE, "video/webm; codecs=vp8") == "video/webm"
    assert validar_mime_para_tipo(MediaAssetKind.RECORDED_TAKE, "audio/webm") == "audio/webm"
    with pytest.raises(ValidationError):
        validar_mime_para_tipo(MediaAssetKind.PROJECT_COVER_IMAGE, "audio/mpeg")


def test_limites_y_rango_recorte() -> None:
    lim = LimitesActivoUsuario(max_tamano_mb=2, max_duracion_segundos=60.0)
    validar_tamano_y_duracion(
        tamano_bytes=1024,
        duracion_segundos=30.0,
        max_tamano_bytes=lim.max_tamano_bytes,
        max_duracion_segundos=lim.max_duracion_segundos,
    )
    with pytest.raises(ValidationError):
        validar_tamano_y_duracion(
            tamano_bytes=lim.max_tamano_bytes + 1,
            duracion_segundos=10.0,
            max_tamano_bytes=lim.max_tamano_bytes,
            max_duracion_segundos=lim.max_duracion_segundos,
        )
    with pytest.raises(ValidationError):
        validar_rango_recorte(5.0, 20.0, duracion_total=12.0)
