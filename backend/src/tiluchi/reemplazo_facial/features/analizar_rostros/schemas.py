from datetime import datetime

from pydantic import BaseModel, Field


class AnalizarRostrosEntrada(BaseModel):
    video_activo_id: str
    intervalo_segundos: float = Field(default=2.0, ge=0.5, le=15.0)
    max_rostros: int = Field(default=12, ge=1, le=30)


class ProcesoAnalisisRostrosSalida(BaseModel):
    proceso_id: str
    proyecto_id: str
    tipo: str
    estado: str
    creado_en: datetime
