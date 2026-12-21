from datetime import datetime

from pydantic import BaseModel, Field


class GenerarMezclaEntrada(BaseModel):
    instrumental_activo_id: str
    toma_activo_id: str
    volumen_voz: float = Field(default=1.0, ge=0.0, le=2.0)
    volumen_pista: float = Field(default=0.85, ge=0.0, le=2.0)
    desfase_ms: int = Field(default=0, ge=-3000, le=3000)


class MezclaProcesoSalida(BaseModel):
    proceso_id: str
    proyecto_id: str
    tipo: str
    estado: str
    creado_en: datetime
