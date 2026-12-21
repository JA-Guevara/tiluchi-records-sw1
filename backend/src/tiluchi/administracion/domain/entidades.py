"""Entidades puras del dominio administracion (RF-71–RF-74)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from tiluchi.shared.domain.errores import ValidationError


@dataclass
class LimitesUsuario:
    usuario_id: str
    max_tamano_mb: int = 250
    max_duracion_segundos: int = 900
    max_procesos_simultaneos: int = 3
    actualizado_en: datetime | None = None

    def __post_init__(self) -> None:
        if not (1 <= self.max_tamano_mb <= 5000):
            raise ValidationError("max_tamano_mb debe estar entre 1 y 5000 MB.")
        if not (10 <= self.max_duracion_segundos <= 7200):
            raise ValidationError("max_duracion_segundos debe estar entre 10 y 7200 segundos.")
        if not (1 <= self.max_procesos_simultaneos <= 20):
            raise ValidationError("max_procesos_simultaneos debe estar entre 1 y 20.")


@dataclass(frozen=True)
class RegistroAuditoria:
    id: str
    evento: str
    usuario_id: str | None
    recurso_tipo: str | None
    recurso_id: str | None
    datos: dict[str, Any] = field(default_factory=dict)
    creado_en: datetime | None = None
