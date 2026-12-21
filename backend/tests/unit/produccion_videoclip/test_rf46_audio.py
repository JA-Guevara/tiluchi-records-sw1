import pytest

from tests.falsos.adaptadores import construir_wav_prueba
from tiluchi.produccion_videoclip.infrastructure.analizador_audio import AnalizadorAudioLocal
from tiluchi.shared.domain.errores import ValidationError


def test_rf46_duracion_real_wav():
    resultado = AnalizadorAudioLocal().analizar(
        "audio.wav", construir_wav_prueba(2.5), duracion_conocida=99
    )
    assert resultado.duracion_segundos == pytest.approx(2.5)
    assert resultado.energia_promedio == 0
    assert resultado.bpm == 0
    assert resultado.secciones_estimadas
    assert resultado.secciones[-1].fin == pytest.approx(2.5)


def test_rf46_rechaza_audio_corrupto():
    analizador = AnalizadorAudioLocal()
    if not analizador._binario:
        pytest.skip("FFmpeg ausente")
    with pytest.raises(ValidationError):
        analizador.analizar("mal.mp3", b"no es audio", duracion_conocida=10)
