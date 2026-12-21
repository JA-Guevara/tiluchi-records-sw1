from typing import Any

from pydantic import BaseModel, Field


class AprobarRevisionEntrada(BaseModel):
    datos: dict[str, Any] = Field(default_factory=dict)


class ControlProcesoSalida(BaseModel):
    id: str
    estado: str
    progreso: int
    mensaje: str
