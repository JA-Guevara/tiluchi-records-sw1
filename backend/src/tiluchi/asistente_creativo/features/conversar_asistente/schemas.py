from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ContextoPantallaEntrada(BaseModel):
    pantalla: str | None = Field(default=None, max_length=40)
    proyecto_id: str | None = Field(default=None, max_length=80)
    proceso_id: str | None = Field(default=None, max_length=80)


class EnviarMensajeEntrada(BaseModel):
    mensaje: str = Field(min_length=1, max_length=4000)
    proyecto_id: str | None = None
    conversacion_id: str | None = None
    stream: bool = False
    contexto: ContextoPantallaEntrada | None = None


class AccionSugeridaSalida(BaseModel):
    tipo: str
    titulo: str
    descripcion: str
    parametros: dict[str, Any] = Field(default_factory=dict)


class MensajeAsistenteSalida(BaseModel):
    conversacion_id: str
    mensaje_id: str
    respuesta: str
    proveedor: str
    gpu_ocupada: bool
    creado_en: datetime
    acciones: list[AccionSugeridaSalida] = Field(default_factory=list)
