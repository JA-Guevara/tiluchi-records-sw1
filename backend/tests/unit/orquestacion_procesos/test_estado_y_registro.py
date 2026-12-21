"""Pruebas unitarias puras de orquestacion_procesos (máquina de estados y registro OCP)."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from tiluchi.orquestacion_procesos.domain.entidades import Proceso
from tiluchi.orquestacion_procesos.domain.registro import RegistroFlujos
from tiluchi.shared.domain.enums import JobStatus, JobType
from tiluchi.shared.domain.errores import ConflictError, ValidationError


def _proceso(estado: JobStatus = JobStatus.PENDING, max_intentos: int = 2) -> Proceso:
    ahora = datetime(2026, 12, 21, 8, 0, tzinfo=timezone.utc)
    return Proceso(
        id="job-1",
        proyecto_id="proj-1",
        usuario_id="user-1",
        tipo=JobType.AUDIO_SEPARATION,
        estado=estado,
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
        max_intentos=max_intentos,
        tiempo_estimado_segundos=30,
        iniciado_en=None,
        completado_en=None,
        creado_en=ahora,
        actualizado_en=ahora,
    )


def test_transiciones_invalidas_y_reencolado_transitorio() -> None:
    ahora = datetime(2026, 12, 21, 8, 5, tzinfo=timezone.utc)
    p = _proceso()
    p.iniciar(ahora)
    p.fallar(mensaje="503 temporal", codigo="AI_UNAVAILABLE", ahora=ahora, reencolar_si_transitorio=True)
    assert p.estado == JobStatus.PENDING

    p.iniciar(ahora)
    p.fallar(mensaje="503 definitivo", codigo="AI_UNAVAILABLE", ahora=ahora, reencolar_si_transitorio=True)
    assert p.estado == JobStatus.FAILED

    p.preparar_reintento(ahora)
    assert p.estado == JobStatus.PENDING
    assert p.intentos == 0

    with pytest.raises(ConflictError):
        p.reanudar_desde_usuario({}, ahora)


def test_registro_flujos_rechaza_tipo_no_registrado() -> None:
    reg = RegistroFlujos()
    with pytest.raises(ValidationError):
        reg.obtener(JobType.PRODUCE_VIDEOCLIP)
