from typing import Any

from pydantic import BaseModel, Field


class PalabraEditadaEntrada(BaseModel):
    texto: str = Field(min_length=1, max_length=120)
    inicio: float = Field(ge=0)
    fin: float = Field(gt=0)


class SegmentoEditadoEntrada(BaseModel):
    inicio: float = Field(ge=0)
    fin: float = Field(gt=0)
    texto: str = Field(min_length=1, max_length=500)
    traduccion: str | None = Field(default=None, max_length=500)
    palabras: list[PalabraEditadaEntrada] = Field(default_factory=list)


class RevisarLetraEntrada(BaseModel):
    segmentos: list[SegmentoEditadoEntrada] | None = None
    letra_manual: str | None = Field(default=None, max_length=25000)
    aprobar_y_continuar: bool = True


class RevisarLetraSalida(BaseModel):
    proceso_id: str
    estado: str
    cantidad_segmentos: int
    segmentos: list[dict[str, Any]]
    mensaje: str
