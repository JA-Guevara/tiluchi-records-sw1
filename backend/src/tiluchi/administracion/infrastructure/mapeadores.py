"""Mapeadores ORM <-> dominio de administracion."""

from __future__ import annotations

from datetime import datetime, timezone

from tiluchi.administracion.domain.entidades import LimitesUsuario, RegistroAuditoria
from tiluchi.administracion.infrastructure.orm import (
    LimitesUsuarioORM,
    RegistroAuditoriaORM,
)


def _utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def limites_desde_orm(fila: LimitesUsuarioORM) -> LimitesUsuario:
    return LimitesUsuario(
        usuario_id=fila.user_id,
        max_tamano_mb=fila.max_file_size_mb,
        max_duracion_segundos=fila.max_duration_seconds,
        max_procesos_simultaneos=fila.max_concurrent_jobs,
        actualizado_en=_utc(fila.updated_at),
    )


def auditoria_desde_orm(fila: RegistroAuditoriaORM) -> RegistroAuditoria:
    return RegistroAuditoria(
        id=fila.id,
        evento=fila.event_name,
        usuario_id=fila.user_id,
        recurso_tipo=fila.resource_type,
        recurso_id=fila.resource_id,
        datos=dict(fila.payload_json or {}),
        creado_en=_utc(fila.created_at),
    )
