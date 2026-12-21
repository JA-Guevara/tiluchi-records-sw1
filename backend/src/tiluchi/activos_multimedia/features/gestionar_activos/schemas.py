from datetime import datetime
from typing import Any

from pydantic import BaseModel


class ActivoItemSalida(BaseModel):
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


class UrlTemporalSalida(BaseModel):
    activo_id: str
    url: str
    nombre_archivo: str
    tipo_mime: str
    disposicion: str


class EliminarActivoSalida(BaseModel):
    mensaje: str
