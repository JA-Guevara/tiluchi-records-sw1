from pydantic import BaseModel, Field


class LimpiarHuerfanosEntrada(BaseModel):
    antiguedad_minutos: int = Field(default=60, ge=1, le=10080)


class LimpiarHuerfanosSalida(BaseModel):
    eliminados: int
    mensaje: str
