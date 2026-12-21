from datetime import datetime

from pydantic import BaseModel


class AvisoSalida(BaseModel):
    id: str
    tipo: str
    titulo: str
    cuerpo: str
    enlace: str | None
    proceso_id: str | None
    proyecto_id: str | None
    estado: str | None
    creada_en: datetime
    leida_en: datetime | None


class CantidadNoLeidosSalida(BaseModel):
    cantidad: int


class MarcadosSalida(BaseModel):
    marcados: int
