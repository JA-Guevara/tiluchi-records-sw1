from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class ParReemplazoEntrada(BaseModel):
    foto_activo_id: str
    frame_referencia: int = Field(default=0, ge=0)
    posicion_rostro: int = Field(default=0, ge=0)


class PlanificarReemplazoEntrada(BaseModel):
    video_activo_id: str
    consentimiento_id: str | None = None
    # Soporta tanto 1 rostro directo (RF-37) como múltiples pares (RF-41)
    foto_activo_id: str | None = None
    frame_referencia: int = Field(default=0, ge=0)
    posicion_rostro: int = Field(default=0, ge=0)
    pares: list[ParReemplazoEntrada] = Field(default_factory=list)
    calidad: Literal["alta", "rapida"] = "alta"
    modo_selector: Literal["reference", "one", "many"] = "reference"
    distancia_rostro: float = Field(default=0.6, ge=0.1, le=1.5)


class ProcesoReemplazoSalida(BaseModel):
    proceso_id: str
    proyecto_id: str
    tipo: str
    estado: str
    posicion_cola: int | None
    creado_en: datetime
