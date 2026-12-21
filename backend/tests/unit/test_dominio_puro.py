"""Pruebas unitarias puras del dominio (sin BD, sin HTTP, sin frameworks)."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from tiluchi.activos_multimedia.domain.reglas import (
    sanitizar_nombre_archivo,
    validar_mime_para_tipo,
    validar_rango_recorte,
    validar_tamano_y_duracion,
)
from tiluchi.administracion.domain.entidades import LimitesUsuario
from tiluchi.asistente_creativo.domain.entidades import sanear_mensaje_usuario
from tiluchi.cuentas_acceso.domain.valores import Correo, PoliticaContrasena
from tiluchi.estudio_karaoke.domain.entidades import (
    EstiloKaraoke,
    OpcionesMezcla,
    PalabraSincronizada,
    SegmentoLetra,
)
from tiluchi.estudio_karaoke.domain.subtitulos import (
    alinear_letra_manual,
    combinar_traducciones,
    generar_ass,
    generar_lrc,
    generar_srt,
)
from tiluchi.orquestacion_procesos.domain.entidades import Proceso
from tiluchi.produccion_videoclip.domain.entidades import (
    EscenaGuion,
    GuionVideoclip,
    enriquecer_prompt_con_estilo,
)
from tiluchi.reemplazo_facial.domain.entidades import ParReemplazo
from tiluchi.shared.domain.enums import (
    EstiloMovimiento,
    FormatoVideo,
    JobStatus,
    JobType,
    MediaAssetKind,
)
from tiluchi.shared.domain.errores import ConflictError, ValidationError


def test_correo_y_politica_contrasena() -> None:
    assert Correo("  Artista@Ejemplo.COM ").valor == "artista@ejemplo.com"
    with pytest.raises(ValidationError):
        Correo("no-es-correo")

    pol = PoliticaContrasena()
    pol.validar("Seguro2026")
    with pytest.raises(ValidationError):
        pol.validar("1234567")
    with pytest.raises(ValidationError):
        pol.validar("sololetras")


def test_reglas_activos_multimedia() -> None:
    assert sanitizar_nombre_archivo("../mi canción!.mp3") == "mi_canci_n_.mp3"
    assert validar_mime_para_tipo(MediaAssetKind.ORIGINAL_AUDIO, "AUDIO/MPEG; charset=utf-8") == "audio/mpeg"
    with pytest.raises(ValidationError):
        validar_mime_para_tipo(MediaAssetKind.ORIGINAL_AUDIO, "image/png")

    with pytest.raises(ValidationError):
        validar_tamano_y_duracion(
            tamano_bytes=0, duracion_segundos=10.0, max_tamano_bytes=1024, max_duracion_segundos=60.0
        )
    with pytest.raises(ValidationError):
        validar_rango_recorte(10.0, 5.0, 30.0)


def test_maquina_estados_proceso_y_reintentos() -> None:
    ahora = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)
    p = Proceso(
        id="p1",
        proyecto_id="pr1",
        usuario_id="u1",
        tipo=JobType.GENERATE_KARAOKE,
        estado=JobStatus.PENDING,
        progreso=0,
        paso_actual=0,
        etapa_actual="separar_voz",
        requiere_gpu=True,
        entrada={},
        estado_intermedio={},
        resultado=None,
        activos_referenciados=[],
        mensaje_error=None,
        codigo_error=None,
        intentos=0,
        max_intentos=2,
        tiempo_estimado_segundos=60,
        iniciado_en=None,
        completado_en=None,
        creado_en=ahora,
        actualizado_en=ahora,
    )
    p.iniciar(ahora)
    assert p.estado == JobStatus.PROCESSING
    assert p.intentos == 1

    p.pausar_para_usuario(
        siguiente_paso=2,
        etapa="transcribir_letra",
        progreso=50,
        datos_revision={"segmentos": []},
        ahora=ahora,
    )
    assert p.estado == JobStatus.WAITING_USER
    assert p.paso_actual == 2

    p.reanudar_desde_usuario({"letra_revisada": True}, ahora)
    assert p.estado == JobStatus.PENDING
    assert p.estado_intermedio["letra_revisada"] is True

    p.iniciar(ahora)
    p.completar({"ok": True}, ahora)
    assert p.estado == JobStatus.COMPLETED
    assert p.progreso == 100

    with pytest.raises(ConflictError):
        p.cancelar(ahora)


def test_subtitulos_karaoke_ass_lrc_srt_y_alineacion_manual() -> None:
    segs = [
        SegmentoLetra(
            inicio=3.5,
            fin=6.0,
            texto="Hola Tiluchi",
            palabras=[
                PalabraSincronizada("Hola", 3.5, 4.5),
                PalabraSincronizada("Tiluchi", 4.5, 6.0),
            ],
        )
    ]
    segs_trad = [SegmentoLetra(inicio=3.5, fin=6.0, texto="Hello Tiluchi")]
    combinados = combinar_traducciones(segs, segs_trad)

    estilo = EstiloKaraoke(
        fuente="Montserrat",
        tamano_fuente=48,
        color_primario="#FFCC00",
        posicion="centro",
        resaltado_por_palabra=True,
        cuenta_regresiva=True,
        mostrar_traduccion=True,
    )
    ass = generar_ass(combinados, estilo)
    assert "ScriptType: v4.00+" in ass
    assert "3..." in ass
    assert "{\\kf" in ass
    assert "Style: Karaoke,Montserrat,48" in ass
    assert "Hello Tiluchi" in ass

    lrc = generar_lrc(combinados)
    assert "[00:03.50]Hola Tiluchi" in lrc

    srt = generar_srt(combinados, incluir_traduccion=True)
    assert "00:00:03,500 --> 00:00:06,000" in srt
    assert "Hello Tiluchi" in srt

    alineados = alinear_letra_manual("Primera línea nueva\nSegunda línea nueva", segs)
    assert len(alineados) == 2
    assert alineados[0].texto == "Primera línea nueva"


def test_dominio_mezcla_facial_videoclip_asistente_y_admin() -> None:
    with pytest.raises(ValidationError):
        OpcionesMezcla(volumen_voz=3.5)

    par = ParReemplazo(foto_activo_id="f1", frame_referencia=12, posicion_rostro=0)
    assert par.a_dict()["foto_activo_id"] == "f1"

    guion = GuionVideoclip(
        idea="Noche en Santa Cruz",
        estilo_visual="neon",
        formato=FormatoVideo.VERTICAL_9_16,
        escenas=[
            EscenaGuion(
                indice=9,
                titulo="Intro",
                descripcion="Plano inicial",
                prompt_visual="tropical avenue at night",
                inicio_segundos=0.0,
                fin_segundos=5.0,
                movimiento=EstiloMovimiento.PANEO,
            )
        ],
    )
    guion.validar_y_normalizar()
    assert guion.escenas[0].indice == 0
    assert "neon" in enriquecer_prompt_con_estilo("avenue", "neon").lower()

    assert sanear_mensaje_usuario("  hola\x00 mundo  ") == "hola mundo"
    with pytest.raises(ValidationError):
        sanear_mensaje_usuario("   ")

    with pytest.raises(ValidationError):
        LimitesUsuario(usuario_id="u1", max_procesos_simultaneos=0)


def test_contrasena_de_mas_de_72_bytes_da_error_claro_y_no_500():
    import pytest

    from tiluchi.shared.domain.errores import ValidationError
    from tiluchi.shared.infrastructure.seguridad.hasher_bcrypt import HasherBcrypt

    hasher = HasherBcrypt(rondas=4)
    with pytest.raises(ValidationError) as error:
        hasher.encriptar("ñ" * 40)
    assert error.value.code == "PASSWORD_TOO_LONG"
    assert hasher.verificar("ñ" * 40, hasher.encriptar("Tiluchi2026")) is False
    assert hasher.verificar("Tiluchi2026", hasher.encriptar("Tiluchi2026")) is True
