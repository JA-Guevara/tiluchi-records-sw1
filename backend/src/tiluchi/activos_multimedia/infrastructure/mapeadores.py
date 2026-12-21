"""Mapeadores ORM <-> dominio de activos_multimedia."""

from __future__ import annotations

from datetime import datetime, timezone

from tiluchi.activos_multimedia.domain.entidades import ActivoMultimedia
from tiluchi.activos_multimedia.infrastructure.orm import ActivoMultimediaORM
from tiluchi.shared.domain.enums import (
    MediaAssetKind,
    MediaAssetOrigin,
    MediaAssetStatus,
)


def _utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def activo_desde_orm(fila: ActivoMultimediaORM) -> ActivoMultimedia:
    return ActivoMultimedia(
        id=fila.id,
        proyecto_id=fila.project_id,
        usuario_id=fila.user_id,
        tipo=MediaAssetKind(fila.kind),
        origen=MediaAssetOrigin(fila.origin),
        estado=MediaAssetStatus(fila.status),
        nombre_archivo=fila.file_name,
        tipo_mime=fila.mime_type,
        clave_objeto=fila.object_key,
        tamano_bytes=fila.size_bytes,
        duracion_segundos=fila.duration_seconds,
        metadatos=dict(fila.metadata_json or {}),
        creado_en=_utc(fila.created_at),
        actualizado_en=_utc(fila.updated_at),
    )
