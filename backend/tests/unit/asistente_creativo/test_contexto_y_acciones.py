"""Pruebas puras del dominio asistente_creativo: contexto, acciones confirmables y rate-limit."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from tiluchi.asistente_creativo.domain.entidades import (
    FiltroStreamingAcciones,
    extraer_acciones_de_respuesta,
    normalizar_pantalla,
    sugerir_acciones_contextuales,
    validar_acciones,
)
from tiluchi.asistente_creativo.infrastructure.limitador import ControlFrecuenciaAsistente
from tiluchi.shared.domain.errores import TooManyRequestsError


class _RelojFalso:
    def __init__(self, ahora: datetime) -> None:
        self._ahora = ahora

    def ahora(self) -> datetime:
        return self._ahora

    def avanzar(self, segundos: int) -> None:
        self._ahora += timedelta(seconds=segundos)


def test_extraer_y_validar_acciones_rechaza_ids_ajenos() -> None:
    bruto = (
        "Puedes separar la pista ahora.\n\n"
        "```acciones\n"
        "[\n"
        '  {"tipo": "separar_audio", "titulo": "Separar canción", "descripcion": "Inicia separación.", '
        '   "parametros": {"proyecto_id": "p1", "audio_activo_id": "a-valido", "calidad_separacion": "alta"}},\n'
        '  {"tipo": "separar_audio", "titulo": "Ajeno", "descripcion": "No debe pasar", '
        '   "parametros": {"proyecto_id": "p-otro", "audio_activo_id": "a-otro"}},\n'
        '  {"tipo": "abrir_pantalla", "titulo": "Path traversal", "descripcion": "Inválido", '
        '   "parametros": {"ruta": "/proyectos/../admin"}},\n'
        '  {"tipo": "borrar_todo", "titulo": "No existe", "descripcion": "Bloqueado", "parametros": {}}\n'
        "]\n"
        "```"
    )
    limpio, propuestas = extraer_acciones_de_respuesta(bruto)
    assert "```acciones" not in limpio
    assert "Puedes separar la pista ahora." in limpio

    validadas = validar_acciones(
        propuestas,
        proyecto_id="p1",
        audios_validos={"a-valido"},
        procesos_reintentables={"j-fail"},
        procesos_guion_editables=set(),
    )
    assert len(validadas) == 1
    assert validadas[0].tipo == "separar_audio"
    assert validadas[0].parametros["audio_activo_id"] == "a-valido"


def test_sugerir_acciones_contextuales_detecta_error_y_revision() -> None:
    acciones_error = sugerir_acciones_contextuales(
        "¿Por qué falló mi proceso?",
        pantalla="procesos",
        proyecto_id="p1",
        primer_audio=("a1", "tema.mp3"),
        proceso_fallido=("j1", "GENERATE_KARAOKE"),
        proceso_revision=None,
    )
    assert any(a.tipo == "reintentar_proceso" and a.parametros["proceso_id"] == "j1" for a in acciones_error)

    acciones_rev = sugerir_acciones_contextuales(
        "¿Cómo reviso la letra pendiente?",
        pantalla="panel",
        proyecto_id="p1",
        primer_audio=None,
        proceso_fallido=None,
        proceso_revision=("j2", "p1", "GENERATE_KARAOKE"),
    )
    assert any(
        a.tipo == "abrir_pantalla" and a.parametros["ruta"] == "/proyectos/p1/karaoke"
        for a in acciones_rev
    )
    assert normalizar_pantalla("reemplazo-facial") == "reemplazo_facial"
    assert normalizar_pantalla("pantalla-inventada") is None


def test_control_frecuencia_bloquea_exceso_y_libera_tras_ventana() -> None:
    reloj = _RelojFalso(datetime(2026, 12, 21, 12, 0, tzinfo=timezone.utc))
    control = ControlFrecuenciaAsistente(reloj, max_mensajes=2, ventana_segundos=60)
    control.verificar_y_registrar("u1")
    control.verificar_y_registrar("u1")
    with pytest.raises(TooManyRequestsError):
        control.verificar_y_registrar("u1")
    # Otro usuario sigue habilitado y tras 61 s u1 recupera cupo
    control.verificar_y_registrar("u2")
    reloj.avanzar(61)
    control.verificar_y_registrar("u1")


def test_filtro_streaming_oculta_bloque_acciones_incluso_dividido_en_fragmentos() -> None:
    filtro = FiltroStreamingAcciones()
    fragmentos = [
        "¡Hola! Estoy listo para ayudarte con **TiluchiRecords**.\n\n`",
        "``acc",
        "iones\n[{\"tipo\": \"crear_proyecto\", \"titulo\": \"Demo\"}]",
        "\n```",
    ]
    visible = "".join(filtro.procesar(f) for f in fragmentos) + filtro.finalizar()
    assert visible.strip() == "¡Hola! Estoy listo para ayudarte con **TiluchiRecords**."
    assert "acciones" not in visible
    assert "```" not in visible


def test_filtro_streaming_conserva_texto_normal_y_comillas_sueltas() -> None:
    filtro = FiltroStreamingAcciones()
    fragmentos = ["Usa el botón ", "`Separar` ", "en tu proyecto."]
    visible = "".join(filtro.procesar(f) for f in fragmentos) + filtro.finalizar()
    assert visible == "Usa el botón `Separar` en tu proyecto."
