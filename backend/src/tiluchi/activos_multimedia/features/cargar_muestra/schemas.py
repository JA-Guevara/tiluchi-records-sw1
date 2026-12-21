from datetime import datetime
from typing import Any

from pydantic import BaseModel


class MuestraCargadaSalida(BaseModel):
    id: str
    proyecto_id: str
    tipo: str
    origen: str
    estado: str
    nombre_archivo: str
    tipo_mime: str
    tamano_bytes: int
    duracion_segundos: float
    metadatos: dict[str, Any]
    creado_en: datetime
