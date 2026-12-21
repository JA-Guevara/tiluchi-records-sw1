"""Mapeadores ORM <-> dominio de orquestacion_procesos."""

from __future__ import annotations

from datetime import datetime, timezone

from tiluchi.orquestacion_procesos.domain.entidades import (
    EstadoEtapa,
    EtapaProceso,
    Proceso,
)
from tiluchi.orquestacion_procesos.infrastructure.orm import EtapaORM, ProcesoORM
from tiluchi.shared.domain.enums import JobStatus, JobType


def _utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def proceso_desde_orm(fila: ProcesoORM) -> Proceso:
    creado = _utc(fila.created_at)
    actualizado = _utc(fila.updated_at)
    assert creado is not None and actualizado is not None
    return Proceso(
        id=fila.id,
        proyecto_id=fila.project_id,
        usuario_id=fila.user_id,
        tipo=JobType(fila.job_type),
        estado=JobStatus(fila.status),
        progreso=fila.progress,
        paso_actual=fila.current_step,
        etapa_actual=fila.current_stage,
        requiere_gpu=bool(fila.requires_gpu),
        entrada=dict(fila.input_json or {}),
        estado_intermedio=dict(fila.intermediate_json or {}),
        resultado=dict(fila.result_json) if fila.result_json is not None else None,
        activos_referenciados=list(fila.referenced_asset_ids or []),
        mensaje_error=fila.error_message,
        codigo_error=fila.error_code,
        intentos=fila.attempts,
        max_intentos=fila.max_attempts,
        tiempo_estimado_segundos=fila.estimated_seconds,
        iniciado_en=_utc(fila.started_at),
        completado_en=_utc(fila.completed_at),
        creado_en=creado,
        actualizado_en=actualizado,
    )


def etapa_desde_orm(fila: EtapaORM) -> EtapaProceso:
    return EtapaProceso(
        id=fila.id,
        proceso_id=fila.job_id,
        nombre=fila.name,
        orden=fila.order_index,
        estado=EstadoEtapa(fila.status),
        progreso=fila.progress,
        mensaje=fila.message,
        iniciada_en=_utc(fila.started_at),
        completada_en=_utc(fila.completed_at),
    )
