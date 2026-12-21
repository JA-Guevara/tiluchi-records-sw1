from datetime import datetime

from pydantic import BaseModel, Field


class DuplicarProyectoEntrada(BaseModel):
    nuevo_titulo: str | None = Field(default=None, max_length=150)


class DuplicarProyectoSalida(BaseModel):
    id: str
    titulo: str
    descripcion: str | None
    portada_activo_id: str | None
    activos_referenciados: int
    creado_en: datetime
