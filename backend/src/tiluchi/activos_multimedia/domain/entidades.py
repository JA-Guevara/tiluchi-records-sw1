"""Entidades puras del dominio activos_multimedia."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from tiluchi.shared.domain.enums import (
    MediaAssetKind,
    MediaAssetOrigin,
    MediaAssetStatus,
)


@dataclass
class ActivoMultimedia:
    id: str
    proyecto_id: str
    usuario_id: str
    tipo: MediaAssetKind
    origen: MediaAssetOrigin
    estado: MediaAssetStatus
    nombre_archivo: str
    tipo_mime: str
    clave_objeto: str
    tamano_bytes: int | None
    duracion_segundos: float | None
    metadatos: dict[str, Any]
    creado_en: datetime
    actualizado_en: datetime


@dataclass(frozen=True)
class LimitesActivoUsuario:
    max_tamano_mb: int = 250
    max_duracion_segundos: float = 900.0

    @property
    def max_tamano_bytes(self) -> int:
        return self.max_tamano_mb * 1024 * 1024
