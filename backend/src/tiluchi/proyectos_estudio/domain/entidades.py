"""Entidades puras del dominio proyectos_estudio."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from tiluchi.shared.domain.errores import ValidationError


def validar_titulo_proyecto(titulo: str) -> str:
    limpio = titulo.strip()
    if not limpio or len(limpio) > 150:
        raise ValidationError(
            "El título del proyecto debe tener entre 1 y 150 caracteres.",
            code="INVALID_PROJECT_TITLE",
        )
    return limpio


@dataclass
class Proyecto:
    id: str
    usuario_id: str
    titulo: str
    descripcion: str | None
    portada_activo_id: str | None
    creado_en: datetime
    actualizado_en: datetime


@dataclass(frozen=True)
class MetricasDashboard:
    procesos_activos: int = 0
    procesos_completados: int = 0
    total_activos: int = 0
    resultados_recientes: list[dict[str, Any]] = field(default_factory=list)
    procesos_recientes: list[dict[str, Any]] = field(default_factory=list)
    conteo_por_proyecto: dict[str, dict[str, int]] = field(default_factory=dict)
