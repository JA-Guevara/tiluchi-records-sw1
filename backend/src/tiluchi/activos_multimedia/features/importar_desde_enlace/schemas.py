from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class ImportarEnlaceEntrada(BaseModel):
    url: str = Field(min_length=8, max_length=2048)
    modo: Literal["audio", "video"] = "audio"
    tipo: str | None = Field(default=None, max_length=64)
    nombre_opcional: str | None = Field(default=None, max_length=160)


class ActivoImportadoSalida(BaseModel):
    id: str
    proyecto_id: str
    tipo: str
    origen: str
    estado: str
    nombre_archivo: str
    tipo_mime: str
    tamano_bytes: int
    duracion_segundos: float | None
    metadatos: dict[str, Any]
    creado_en: datetime
