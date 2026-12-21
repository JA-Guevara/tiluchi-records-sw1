from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class VistaPreviaFacialEntrada(BaseModel):
    video_activo_id: str
    foto_activo_id: str
    consentimiento_id: str | None = None
    frame_referencia: int = Field(default=0, ge=0)
    posicion_rostro: int = Field(default=0, ge=0)
    calidad: Literal["alta", "rapida"] = "rapida"
    modo_selector: Literal["reference", "one", "many"] = "reference"
    distancia_rostro: float = Field(default=0.6, ge=0.1, le=1.5)


class ProcesoVistaPreviaSalida(BaseModel):
    proceso_id: str
    proyecto_id: str
    tipo: str
    estado: str
    creado_en: datetime
