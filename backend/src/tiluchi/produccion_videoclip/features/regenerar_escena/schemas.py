from typing import Any

from pydantic import BaseModel, Field


class RegenerarEscenaEntrada(BaseModel):
    prompt_visual: str | None = Field(default=None, min_length=3, max_length=800)
    semilla: int | None = Field(default=None, ge=0)
    imagen_propia_activo_id: str | None = None


class RegenerarEscenaSalida(BaseModel):
    proceso_id: str
    indice: int
    imagen_activo_id: str
    semilla: int | None
    escena: dict[str, Any]
    mensaje: str
