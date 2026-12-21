from datetime import datetime

from pydantic import BaseModel, Field


class RecortarActivoEntrada(BaseModel):
    inicio_segundos: float = Field(ge=0)
    fin_segundos: float = Field(gt=0)
    nombre_salida: str | None = Field(default=None, max_length=160)


class RecortarActivoSalida(BaseModel):
    id: str
    proyecto_id: str
    tipo: str
    nombre_archivo: str
    tamano_bytes: int
    duracion_segundos: float
    creado_en: datetime
