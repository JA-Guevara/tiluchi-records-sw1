from datetime import datetime

from pydantic import BaseModel, Field


class ActualizarLimitesEntrada(BaseModel):
    max_tamano_mb: int = Field(default=250, ge=1, le=5000)
    max_duracion_segundos: int = Field(default=900, ge=10, le=7200)
    max_procesos_simultaneos: int = Field(default=3, ge=1, le=20)


class LimitesUsuarioSalida(BaseModel):
    usuario_id: str
    max_tamano_mb: int
    max_duracion_segundos: int
    max_procesos_simultaneos: int
    actualizado_en: datetime | None
