"""Pruebas optativas: requieren servicios locales disponibles y una BD dedicada."""

import io
import json
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path

import pytest
from alembic.config import Config
from dotenv import dotenv_values
from PIL import Image
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import make_url

from alembic import command
from tests.falsos.adaptadores import SeparadorVozFalso, construir_wav_prueba
from tiluchi.activos_multimedia.contenedor import servicio_subir_activo
from tiluchi.config.contenedor import inicializar_contenedor
from tiluchi.config.settings import Settings
from tiluchi.cuentas_acceso.contenedor import servicio_registrar_usuario
from tiluchi.orquestacion_procesos.contenedor import obtener_estado, servicio_crear_proceso
from tiluchi.proyectos_estudio.contenedor import servicio_gestionar_proyectos
from tiluchi.shared.infrastructure.ia_local.cliente_ollama import ClienteOllama
from tiluchi.shared.infrastructure.ia_local.cliente_servidor_modelos import ClienteServidorModelos


def _env_prueba(nombre: str) -> str | None:
    """Leer solo opciones de prueba; las variables del proceso tienen prioridad."""
    if nombre in os.environ:
        return os.environ[nombre]
    archivo = Path(__file__).resolve().parents[2] / ".env"
    return dotenv_values(archivo).get(nombre)


def _cliente_modelos(cfg: Settings) -> ClienteServidorModelos:
    return ClienteServidorModelos(
        cfg.SERVIDOR_MODELOS_URL, timeout_largo=cfg.SERVIDOR_MODELOS_TIMEOUT
    )


def _cliente_ollama(cfg: Settings) -> ClienteOllama:
    return ClienteOllama(
        cfg.OLLAMA_BASE_URL,
        modelo_defecto=cfg.OLLAMA_MODELO,
        timeout=cfg.OLLAMA_TIMEOUT,
        think=cfg.OLLAMA_THINK,
        num_ctx=cfg.OLLAMA_NUM_CTX,
        keep_alive=cfg.OLLAMA_KEEP_ALIVE,
    )


_MATERIAL_SINTETICO = Path(__file__).resolve().parents[1] / "fixtures" / "ia_real"


def _audio_prueba() -> tuple[str, bytes]:
    archivo = _env_prueba("TILUCHI_TEST_AUDIO")
    ruta = Path(archivo) if archivo else _MATERIAL_SINTETICO / "voz-sintetica.wav"
    return ruta.name, ruta.read_bytes()


@pytest.mark.ia_local
def test_contrato_ia_local():
    if _env_prueba("TILUCHI_TEST_IA") != "1":
        pytest.skip("Activar TILUCHI_TEST_IA=1 con ia-local encendida")
    cliente = _cliente_modelos(Settings())
    assert cliente.salud().get("estado") == "ok"
    assert isinstance(cliente.modelos().get("modelos"), list)


@pytest.mark.ollama
def test_ollama_real():
    if _env_prueba("TILUCHI_TEST_OLLAMA") != "1":
        pytest.skip("Activar TILUCHI_TEST_OLLAMA=1 para probar lenguaje local")
    cliente = _cliente_ollama(Settings())
    salud = cliente.salud()
    assert salud["disponible"], "Ollama no responde"
    assert cliente.modelo in salud["modelos"], "Modelo configurado no descargado"
    assert cliente.chat([{"role": "user", "content": "Responde brevemente: hola"}]).strip()


@pytest.mark.gemini
def test_gemini_real_con_guion_estructurado(monkeypatch):
    if _env_prueba("TILUCHI_TEST_GEMINI") != "1":
        pytest.skip("Activar TILUCHI_TEST_GEMINI=1 para usar la API de Gemini")
    from tiluchi.produccion_videoclip.domain.entidades import AnalisisAudio, SeccionAudio
    from tiluchi.produccion_videoclip.infrastructure.guionista_llm import GuionistaLLM
    from tiluchi.shared.domain.enums import EstiloMovimiento
    from tiluchi.shared.infrastructure.llm.cadena import CadenaLLM
    from tiluchi.shared.infrastructure.llm.cliente_gemini import ClienteGemini

    cfg = Settings()
    assert cfg.AI_API_KEY, "Falta AI_API_KEY"
    cadena = CadenaLLM(
        modo="gemini",
        ollama=_cliente_ollama(cfg),
        gemini=ClienteGemini(cfg.AI_API_KEY, cfg.AI_MODEL, timeout=cfg.AI_TIMEOUT),
    )
    respuesta = cadena.responder(
        [{"role": "user", "content": "Responde brevemente: hola"}], permitir_local=False
    )
    assert respuesta and respuesta[0].strip() and respuesta[1] == "gemini", (
        "Gemini real no respondio"
    )
    # Impedir que Ollama o el respaldo determinista oculten un fallo de Gemini en el guion.
    original = cadena.responder
    respuestas = []

    def registrar(mensajes, *, formato_json=False, permitir_local=True):
        resultado = original(mensajes, formato_json=formato_json, permitir_local=False)
        respuestas.append(resultado)
        return resultado

    monkeypatch.setattr(cadena, "responder", registrar)
    analisis = AnalisisAudio(3, 100, 0.5, [SeccionAudio("intro", 0, 3, 0.5)])
    escenas = GuionistaLLM(cadena).proponer_escenas(
        idea="Paisaje natural",
        estilo_visual="cinematografico",
        analisis=analisis,
        movimiento_defecto=EstiloMovimiento.ZOOM,
    )
    assert respuestas and respuestas[-1] and respuestas[-1][1] == "gemini"
    datos = json.loads(respuestas[-1][0])
    assert isinstance(datos, dict) and datos.get("escenas")
    primera = datos["escenas"][0]
    assert primera.get("titulo") and primera.get("descripcion") and primera.get("prompt_visual")
    assert len(escenas) == 1 and escenas[0].titulo == primera["titulo"].strip()[:120]
    assert escenas[0].inicio_segundos == 0 and escenas[0].fin_segundos == 3


@pytest.mark.postgres
def test_rnf01_rnf02_postgres_migraciones_y_concurrencia(tmp_path, monkeypatch):
    url = _env_prueba("TILUCHI_TEST_POSTGRES_URL")
    if not url:
        pytest.skip("Configurar TILUCHI_TEST_POSTGRES_URL con postgres de pruebas")
    dburl = make_url(url)
    assert dburl.get_backend_name() == "postgresql" and (dburl.database or "").endswith("_test"), (
        "Usar exclusivamente BD vacia cuyo nombre termine en _test"
    )
    configuracion = dotenv_values(Path(__file__).resolve().parents[2] / ".env")
    url_app = os.getenv("DATABASE_URL") or configuracion.get("DATABASE_URL")
    if url_app:
        app = make_url(url_app)
        assert (dburl.host, dburl.port or 5432, dburl.database) != (
            app.host,
            app.port or 5432,
            app.database,
        ), "La BD de prueba no puede ser la BD de la aplicacion"
    dburl = dburl.update_query_dict({"connect_timeout": dburl.query.get("connect_timeout", "5")})
    url = dburl.render_as_string(hide_password=False)
    engine = create_engine(url)
    try:
        with engine.connect() as conexion:
            tablas = set(inspect(conexion).get_table_names())
            assert not tablas - {"alembic_version"}, "La BD de pruebas debe estar vacia"
            if "alembic_version" in tablas:
                assert (
                    conexion.execute(text("SELECT count(*) FROM alembic_version")).scalar() == 0
                ), "La BD de prueba tiene migraciones activas"
    finally:
        engine.dispose()
    monkeypatch.setenv("DATABASE_URL", url)
    conf = Config(str(Path(__file__).resolve().parents[2] / "alembic.ini"))
    command.upgrade(conf, "head")
    try:
        cfg = Settings(
            _env_file=None,
            APP_ENV="test",
            JWT_SECRET="secret-only-for-isolated-tests-123456789",
            DATABASE_URL=url,
            STORAGE_LOCAL_DIR=str(tmp_path / "data"),
        )
        g = inicializar_contenedor(
            cfg, crear_tablas=False, adaptadores_extra={"separador": SeparadorVozFalso()}
        )
        u = (
            servicio_registrar_usuario()
            .ejecutar(correo="pg@tiluchi.com", contrasena="Tiluchi2026")
            .usuario
        )
        p = servicio_gestionar_proyectos().crear(usuario_id=u.id, titulo="Prueba Postgres")
        s = servicio_subir_activo()
        a = s.solicitar(
            proyecto_id=p.id,
            usuario_id=u.id,
            tipo="ORIGINAL_AUDIO",
            nombre_archivo="tema.wav",
            tipo_mime="audio/wav",
        ).activo
        g.almacenamiento.guardar_bytes(a.clave_objeto, construir_wav_prueba(2), "audio/wav")
        s.confirmar(activo_id=a.id, usuario_id=u.id)
        for _ in range(2):
            servicio_crear_proceso().ejecutar(
                proyecto_id=p.id,
                usuario_id=u.id,
                tipo="AUDIO_SEPARATION",
                entrada={"audio_activo_id": a.id, "calidad_separacion": "alta"},
            )
        repo = obtener_estado().procesos
        ahora = g.reloj.ahora()
        viejo = ahora - timedelta(hours=1)
        with ThreadPoolExecutor(max_workers=2) as pool:
            resultados = list(
                pool.map(lambda _: repo.reclamar_siguiente_pendiente(viejo), range(2))
            )
        assert sum(x is not None for x in resultados) == 1
        assert repo.recuperar_abandonados(ahora - timedelta(minutes=20), ahora) == 1
        assert repo.reclamar_siguiente_pendiente(ahora) is not None
        g.engine.dispose()
    finally:
        command.downgrade(conf, "base")
        limpieza = create_engine(url)
        with limpieza.begin() as conexion:
            conexion.execute(text("DROP TABLE IF EXISTS alembic_version"))
        limpieza.dispose()


@pytest.mark.ia_local
@pytest.mark.parametrize("modelo", ["demucs", "roformer"])
def test_inferencia_separacion_real(modelo):
    if _env_prueba("TILUCHI_TEST_IA_INFERENCIA") != "1":
        pytest.skip("Activar TILUCHI_TEST_IA_INFERENCIA=1 con modelos descargados")
    from tiluchi.activos_multimedia.infrastructure.medidor_ffprobe import MedidorFfprobe
    from tiluchi.estudio_karaoke.infrastructure.adaptador_ia import SeparadorServidorModelos

    cfg = Settings()
    nombre, audio = _audio_prueba()
    pistas = SeparadorServidorModelos(_cliente_modelos(cfg)).separar(nombre, audio, modelo=modelo)
    medidor = MedidorFfprobe(cfg.FFPROBE_PATH or None)
    assert medidor.medir(pistas.voz_bytes, "audio/wav") > 0
    assert medidor.medir(pistas.instrumental_bytes, "audio/wav") > 0


@pytest.mark.ia_local
def test_inferencia_whisper_real():
    if _env_prueba("TILUCHI_TEST_IA_INFERENCIA") != "1":
        pytest.skip("Activar TILUCHI_TEST_IA_INFERENCIA=1 con Whisper descargado")
    from tiluchi.estudio_karaoke.infrastructure.adaptador_ia import TranscriptorServidorModelos

    nombre, audio = _audio_prueba()
    audio_propio = bool(_env_prueba("TILUCHI_TEST_AUDIO"))
    idioma = _env_prueba("TILUCHI_TEST_IDIOMA") or ("es" if audio_propio else "en")
    resultado = TranscriptorServidorModelos(_cliente_modelos(Settings())).transcribir(
        nombre, audio, idioma=idioma
    )
    assert resultado.idioma and isinstance(resultado.texto, str)
    assert all(s.fin >= s.inicio for s in resultado.segmentos)
    assert resultado.texto.strip() and resultado.segmentos, "El audio de voz debe producir texto"
    if not audio_propio:
        assert "transcription" in resultado.texto.lower() and "test" in resultado.texto.lower()


@pytest.mark.ia_local
def test_inferencia_videoclip_real():
    if _env_prueba("TILUCHI_TEST_IA_INFERENCIA") != "1":
        pytest.skip("Activar TILUCHI_TEST_IA_INFERENCIA=1 con Stable Diffusion descargado")
    from tiluchi.activos_multimedia.infrastructure.medidor_ffprobe import MedidorFfprobe
    from tiluchi.produccion_videoclip.infrastructure.adaptador_ia import (
        GeneradorImagenServidorModelos,
    )
    from tiluchi.produccion_videoclip.infrastructure.compositor_ffmpeg import (
        CompositorVideoclipFfmpeg,
    )
    from tiluchi.shared.domain.enums import EstiloMovimiento

    cfg = Settings()
    imagen, semilla = GeneradorImagenServidorModelos(_cliente_modelos(cfg)).generar(
        prompt="minimalist landscape of a blue mountain",
        negative_prompt="text, watermark",
        ancho=256,
        alto=256,
        pasos=4,
        semilla=0,
    )
    with Image.open(io.BytesIO(imagen)) as comprobacion:
        assert comprobacion.size == (256, 256)
        comprobacion.verify()
    assert semilla == 0
    comp = CompositorVideoclipFfmpeg(cfg.FFMPEG_PATH or None)
    clip = comp.animar_imagen_estatica(
        imagen_bytes=imagen,
        duracion_segundos=1,
        movimiento=EstiloMovimiento.ZOOM,
        ancho=256,
        alto=256,
    )
    final = comp.componer_videoclip(
        clips_bytes=[clip], audio_bytes=construir_wav_prueba(1), ancho=256, alto=256
    )
    assert MedidorFfprobe(cfg.FFPROBE_PATH or None).medir(final, "video/mp4") > 0


@pytest.mark.ia_local
def test_inferencia_rostral_real():
    if _env_prueba("TILUCHI_TEST_IA_INFERENCIA") != "1":
        pytest.skip("Activar TILUCHI_TEST_IA_INFERENCIA=1 con FaceFusion descargado")
    video, foto = _env_prueba("TILUCHI_TEST_VIDEO"), _env_prueba("TILUCHI_TEST_FOTO")
    if video or foto:
        assert video and foto, "Definir ambos archivos propios con consentimiento"
    else:
        video = str(_MATERIAL_SINTETICO / "video-sintetico.mp4")
        foto = str(_MATERIAL_SINTETICO / "retrato-sintetico.png")
    from tiluchi.activos_multimedia.infrastructure.medidor_ffprobe import MedidorFfprobe
    from tiluchi.reemplazo_facial.infrastructure.adaptador_ia import (
        DetectorRostrosServidorModelos,
        ReemplazadorRostrosServidorModelos,
    )
    from tiluchi.reemplazo_facial.infrastructure.marcador_ffmpeg import ProcesadorVideoFacialFfmpeg

    cfg = Settings()
    cliente = _cliente_modelos(cfg)
    v, f = Path(video), Path(foto)
    vb, fb = v.read_bytes(), f.read_bytes()
    rostros = DetectorRostrosServidorModelos(cliente).detectar(v.name, vb)
    assert rostros, "No se detectaron rostros en el video autorizado"
    r = rostros[0]
    resultado, _ = ReemplazadorRostrosServidorModelos(cliente).reemplazar_en_video(
        nombre_video=v.name,
        video_bytes=vb,
        nombre_foto=f.name,
        foto_bytes=fb,
        frame_referencia=r.frame_referencia,
        posicion_rostro=r.posicion_rostro,
    )
    marcado = ProcesadorVideoFacialFfmpeg(cfg.FFMPEG_PATH or None).aplicar_marca_agua_ia(resultado)
    assert MedidorFfprobe(cfg.FFPROBE_PATH or None).medir(marcado, "video/mp4") > 0
