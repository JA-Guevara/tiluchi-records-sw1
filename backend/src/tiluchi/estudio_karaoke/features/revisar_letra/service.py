"""Caso de uso RF-29 + RF-30: revisar/editar letra sincronizada o pegar letra y reanudar."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from tiluchi.estudio_karaoke.domain.entidades import SegmentoLetra
from tiluchi.estudio_karaoke.domain.subtitulos import alinear_letra_manual
from tiluchi.orquestacion_procesos import api as procesos_api
from tiluchi.shared.domain.enums import JobStatus, JobType
from tiluchi.shared.domain.errores import ConflictError, ValidationError


@dataclass(frozen=True)
class ResultadoRevisionLetra:
    proceso_id: str
    estado: str
    segmentos: list[dict[str, Any]]


class ServicioRevisarLetra:
    def ejecutar(
        self,
        *,
        proyecto_id: str,
        proceso_id: str,
        usuario_id: str,
        segmentos_editados: list[dict[str, Any]] | None = None,
        letra_manual: str | None = None,
        aprobar_y_continuar: bool = True,
    ) -> ResultadoRevisionLetra:
        proceso = procesos_api.obtener_proceso(proceso_id, usuario_id=usuario_id)
        if proceso.proyecto_id != proyecto_id or proceso.tipo != JobType.GENERATE_KARAOKE:
            raise ValidationError(
                "El proceso indicado no corresponde a un karaoke de este proyecto.",
                code="INVALID_KARAOKE_JOB",
            )
        if proceso.estado != JobStatus.WAITING_USER:
            raise ConflictError(
                "Solo puedes editar la letra cuando el proceso está esperando revisión.",
                code="JOB_NOT_WAITING_USER",
            )

        actuales = [
            SegmentoLetra.desde_dict(s)
            for s in (proceso.estado_intermedio.get("segmentos") or [])
            if isinstance(s, dict)
        ]

        if segmentos_editados is not None:
            if not segmentos_editados:
                raise ValidationError(
                    "Debes incluir al menos un segmento de letra.", code="EMPTY_LYRICS"
                )
            nuevos = [SegmentoLetra.desde_dict(s) for s in segmentos_editados]
        elif letra_manual and letra_manual.strip():
            nuevos = alinear_letra_manual(letra_manual, actuales)
        else:
            nuevos = actuales

        datos = {
            "segmentos": [s.a_dict() for s in nuevos],
            "letra_revisada": True,
        }
        if aprobar_y_continuar:
            actualizado = procesos_api.reanudar_proceso_esperando(
                proceso_id, usuario_id, datos
            )
        else:
            actualizado = procesos_api.actualizar_estado_intermedio(
                proceso_id, usuario_id, datos
            )

        return ResultadoRevisionLetra(
            proceso_id=actualizado.id,
            estado=actualizado.estado.value,
            segmentos=datos["segmentos"],
        )
