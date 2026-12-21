"""Pruebas unitarias puras de estudio_karaoke (subtítulos ASS/LRC/SRT, estilos y mezcla)."""

from __future__ import annotations

import pytest

from tiluchi.estudio_karaoke.domain.entidades import (
    EstiloKaraoke,
    OpcionesMezcla,
    SegmentoLetra,
)
from tiluchi.estudio_karaoke.domain.subtitulos import (
    alinear_letra_manual,
    generar_ass,
    generar_lrc,
    generar_srt,
    hex_a_color_ass,
)
from tiluchi.shared.domain.errores import ValidationError


def test_color_ass_y_validaciones_de_estilo_y_mezcla() -> None:
    assert hex_a_color_ass("#10B981") == "&H0081B910"
    assert hex_a_color_ass("invalido") == "&H00FFFFFF"

    with pytest.raises(ValidationError):
        EstiloKaraoke(tamano_fuente=8)
    with pytest.raises(ValidationError):
        OpcionesMezcla(desfase_ms=5000)


def test_alineacion_manual_y_exportacion_multiformato() -> None:
    base = [SegmentoLetra(inicio=2.0, fin=8.0, texto="original")]
    alineados = alinear_letra_manual("Verso uno\nVerso dos\nVerso tres", base)
    assert len(alineados) == 3
    assert alineados[0].inicio == pytest.approx(2.0, abs=0.05)

    ass = generar_ass(alineados, EstiloKaraoke(resaltado_por_palabra=True, cuenta_regresiva=True))
    assert "Dialogue: 1," in ass
    assert "{\\kf" in ass
    assert "[00:02.00]Verso uno" in generar_lrc(alineados)
    assert "1\n00:00:02,000 -->" in generar_srt(alineados)
