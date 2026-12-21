"""Mapeadores ORM <-> dominio de proyectos_estudio."""

from __future__ import annotations

from datetime import datetime, timezone

from tiluchi.proyectos_estudio.domain.entidades import Proyecto
from tiluchi.proyectos_estudio.infrastructure.orm import ProyectoORM


def _utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def proyecto_desde_orm(fila: ProyectoORM) -> Proyecto:
    return Proyecto(
        id=fila.id,
        usuario_id=fila.user_id,
        titulo=fila.title,
        descripcion=fila.description,
        portada_activo_id=fila.cover_asset_id,
        creado_en=_utc(fila.created_at),
        actualizado_en=_utc(fila.updated_at),
    )
