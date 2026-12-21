from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class CrearProcesoEntrada(BaseModel):
    tipo: str = Field(min_length=3, max_length=60)
    entrada: dict[str, Any] = Field(default_factory=dict)


class EtapaSalida(BaseModel):
    id: str
    nombre: str
    orden: int
    estado: str
    progreso: int
    mensaje: str | None


class ProcesoCreadoSalida(BaseModel):
    id: str
    proyecto_id: str
    tipo: str
    estado: str
    progreso: int
    etapa_actual: str | None
    posicion_cola: int | None
    tiempo_estimado_segundos: int | None
    etapas: list[EtapaSalida]
    creado_en: datetime
