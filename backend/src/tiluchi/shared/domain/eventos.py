"""Eventos de dominio inmutables para desacoplar módulos (Observer / DIP)."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(frozen=True)
class EventoDominio:
    nombre: str
    usuario_id: str | None = None
    recurso_tipo: str | None = None
    recurso_id: str | None = None
    datos: dict[str, Any] = field(default_factory=dict)
    ocurrido_en: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
