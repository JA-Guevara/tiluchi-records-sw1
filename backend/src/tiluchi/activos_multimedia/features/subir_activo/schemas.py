from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class SolicitarSubidaEntrada(BaseModel):
    tipo: str = Field(min_length=3, max_length=60)
    nombre_archivo: str = Field(min_length=1, max_length=200)
    tipo_mime: str = Field(min_length=3, max_length=100)
    tamano_estimado_bytes: int | None = Field(default=None, ge=1)
    duracion_segundos: float | None = Field(default=None, gt=0)


class SolicitarSubidaSalida(BaseModel):
    activo_id: str
    url_subida: str
    clave_objeto: str
    tamano_max_bytes: int
    expira_segundos: int


class ConfirmarSubidaEntrada(BaseModel):
    duracion_segundos: float | None = Field(default=None, gt=0)
    metadatos: dict[str, Any] = Field(default_factory=dict)


class ActivoSalida(BaseModel):
    id: str
    proyecto_id: str
    tipo: str
    origen: str
    estado: str
    nombre_archivo: str
    tipo_mime: str
    tamano_bytes: int | None
    duracion_segundos: float | None
    metadatos: dict[str, Any]
    creado_en: datetime
