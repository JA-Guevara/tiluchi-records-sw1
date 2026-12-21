"""Mapeadores ORM <-> dominio de asistente_creativo."""

from __future__ import annotations

from datetime import datetime, timezone

from tiluchi.asistente_creativo.domain.entidades import (
    ConversacionAsistente,
    MensajeAsistente,
)
from tiluchi.asistente_creativo.infrastructure.orm import (
    ConversacionAsistenteORM,
    MensajeAsistenteORM,
)


def _utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def conversacion_desde_orm(
    fila: ConversacionAsistenteORM, mensajes: list[MensajeAsistente] | None = None
) -> ConversacionAsistente:
    return ConversacionAsistente(
        id=fila.id,
        proyecto_id=fila.project_id,
        usuario_id=fila.user_id,
        titulo=fila.title,
        creado_en=_utc(fila.created_at),
        actualizado_en=_utc(fila.updated_at),
        mensajes=list(mensajes or []),
    )


def mensaje_desde_orm(fila: MensajeAsistenteORM) -> MensajeAsistente:
    return MensajeAsistente(
        id=fila.id,
        conversacion_id=fila.conversation_id,
        rol=fila.role,  # type: ignore[arg-type]
        contenido=fila.content,
        proveedor=fila.provider,
        creado_en=_utc(fila.created_at),
    )
