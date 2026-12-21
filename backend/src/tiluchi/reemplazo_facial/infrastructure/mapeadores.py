"""Mapeadores ORM <-> dominio de reemplazo_facial."""

from __future__ import annotations

from datetime import datetime, timezone

from tiluchi.reemplazo_facial.domain.entidades import ConsentimientoFacial
from tiluchi.reemplazo_facial.infrastructure.orm import ConsentimientoFacialORM


def _utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def consentimiento_desde_orm(fila: ConsentimientoFacialORM) -> ConsentimientoFacial:
    return ConsentimientoFacial(
        id=fila.id,
        proyecto_id=fila.project_id,
        usuario_id=fila.user_id,
        aceptado=bool(fila.accepted),
        texto_consentimiento=fila.consent_text,
        ip=fila.ip_address,
        user_agent=fila.user_agent,
        activos_asociados=list(fila.related_asset_ids or []),
        revocado_en=_utc(fila.revoked_at),
        creado_en=_utc(fila.created_at),
    )
