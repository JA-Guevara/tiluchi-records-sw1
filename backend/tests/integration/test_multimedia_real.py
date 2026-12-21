import io
import subprocess

import pytest
from PIL import Image

from tests.falsos.adaptadores import construir_wav_prueba
from tiluchi.activos_multimedia.infrastructure.medidor_ffprobe import MedidorFfprobe
from tiluchi.activos_multimedia.infrastructure.recortador_ffmpeg import RecortadorFfmpeg
from tiluchi.estudio_karaoke.domain.entidades import EstiloKaraoke, OpcionesMezcla, SegmentoLetra
from tiluchi.estudio_karaoke.domain.subtitulos import generar_ass
from tiluchi.estudio_karaoke.infrastructure.renderizador_ffmpeg import RenderizadorKaraokeFfmpeg
from tiluchi.produccion_videoclip.infrastructure.analizador_audio import AnalizadorAudioLocal
from tiluchi.produccion_videoclip.infrastructure.compositor_ffmpeg import CompositorVideoclipFfmpeg
from tiluchi.reemplazo_facial.infrastructure.marcador_ffmpeg import ProcesadorVideoFacialFfmpeg
from tiluchi.shared.domain.enums import EstiloMovimiento
from tiluchi.shared.infrastructure.binarios_media import resolver_binario

pytestmark = pytest.mark.ffmpeg


@pytest.fixture
def binarios():
    ffmpeg = resolver_binario("ffmpeg")
    if not ffmpeg or not resolver_binario("ffprobe"):
        pytest.skip("FFmpeg/FFprobe no instalados")
    return ffmpeg


def test_rf20_rf46_mp3_duracion_real(binarios, tmp_path):
    ruta = tmp_path / "tema.mp3"
    subprocess.run(
        [
            binarios,
            "-y",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=2.5",
            str(ruta),
        ],
        check=True,
    )
    audio = ruta.read_bytes()
    assert MedidorFfprobe().medir(audio, "audio/mpeg") == pytest.approx(2.5, abs=0.15)
    analisis = AnalizadorAudioLocal().analizar("tema.mp3", audio, duracion_conocida=89)
    assert analisis.duracion_segundos == pytest.approx(2.5, abs=0.15)
    assert analisis.energia_promedio > 0
    assert analisis.metodo in {"librosa", "estimacion_numpy"}
    assert analisis.secciones_estimadas


def test_rf22_recorte_real(binarios):
    wav = construir_wav_prueba(3)
    cortado, _ = RecortadorFfmpeg().recortar(
        wav, extension="wav", inicio_segundos=0.5, fin_segundos=1.5
    )
    assert MedidorFfprobe().medir(cortado, "audio/wav") == pytest.approx(1.0, abs=0.1)


def test_rf25_karaoke_real(binarios):
    estilo = EstiloKaraoke()
    ass = generar_ass([SegmentoLetra(inicio=0, fin=1, texto="Hola", palabras=[])], estilo)
    video = RenderizadorKaraokeFfmpeg().renderizar_video_karaoke(
        instrumental_bytes=construir_wav_prueba(1), subtitulos_ass=ass, estilo=estilo
    )
    assert MedidorFfprobe().medir(video, "video/mp4") >= 0.9


def test_rf33_mezcla_real(binarios):
    wav = construir_wav_prueba(1)
    resultado, mime = RenderizadorKaraokeFfmpeg().mezclar_interpretacion(
        instrumental_bytes=wav,
        toma_bytes=wav,
        toma_es_video=False,
        opciones=OpcionesMezcla(desfase_ms=100),
    )
    assert mime == "audio/mpeg"
    assert MedidorFfprobe().medir(resultado, mime) == pytest.approx(1, abs=0.2)


def test_rf44_marca_real_y_rf56_composicion(binarios):
    buf = io.BytesIO()
    Image.new("RGB", (320, 240), "blue").save(buf, format="PNG")
    comp = CompositorVideoclipFfmpeg()
    clip1 = comp.animar_imagen_estatica(
        imagen_bytes=buf.getvalue(),
        duracion_segundos=1.4,
        movimiento=EstiloMovimiento.ZOOM,
        ancho=320,
        alto=240,
        escena_indice=0,
        bpm=120.0,
        es_estribillo=False,
    )
    clip2 = comp.adaptar_clip_animado(
        clip_bytes=clip1,
        duracion_segundos=1.6,
        ancho=320,
        alto=240,
        escena_indice=1,
        bpm=120.0,
        es_estribillo=True,
    )
    final = comp.componer_videoclip(
        clips_bytes=[clip1, clip2],
        audio_bytes=construir_wav_prueba(3),
        ancho=320,
        alto=240,
    )
    marcado = ProcesadorVideoFacialFfmpeg().aplicar_marca_agua_ia(final)
    assert MedidorFfprobe().medir(marcado, "video/mp4") >= 2.0
    frame_bytes = ProcesadorVideoFacialFfmpeg().extraer_fotograma_video(marcado, frame_indice=10)
    assert frame_bytes.startswith(b"\xff\xd8")


def test_rf20_webm_sin_duracion_en_cabecera(binarios, tmp_path):
    # Escribir por pipe reproduce el contenedor sin seek al grabar desde navegador.
    resultado = subprocess.run(
        [
            binarios,
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=2",
            "-c:a",
            "libopus",
            "-f",
            "webm",
            "pipe:1",
        ],
        capture_output=True,
        check=True,
    )
    assert MedidorFfprobe().medir(resultado.stdout, "audio/webm") == pytest.approx(2, abs=0.15)
