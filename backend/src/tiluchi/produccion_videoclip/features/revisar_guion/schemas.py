from typing import Any, Literal

from pydantic import BaseModel, Field


class EscenaEditadaEntrada(BaseModel):
    titulo: str = Field(min_length=1, max_length=120)
    descripcion: str = Field(default="", max_length=500)
    prompt_visual: str = Field(min_length=3, max_length=800)
    inicio_segundos: float = Field(ge=0)
    fin_segundos: float = Field(gt=0)
    movimiento: Literal["zoom", "paneo", "svd"] = "zoom"
    imagen_propia_activo_id: str | None = None
    imagen_generada_activo_id: str | None = None
    semilla: int | None = None


class RevisarGuionEntrada(BaseModel):
    escenas: list[EscenaEditadaEntrada] = Field(min_length=1, max_length=24)
    aprobar_y_continuar: bool = True


class RevisarGuionSalida(BaseModel):
    proceso_id: str
    estado: str
    cantidad_escenas: int
    escenas: list[dict[str, Any]]
    mensaje: str
