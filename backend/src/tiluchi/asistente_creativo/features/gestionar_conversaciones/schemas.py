from datetime import datetime

from pydantic import BaseModel


class MensajeHistorialSalida(BaseModel):
    id: str
    rol: str
    contenido: str
    proveedor: str | None
    creado_en: datetime


class ConversacionResumenSalida(BaseModel):
    id: str
    proyecto_id: str | None
    titulo: str
    creado_en: datetime
    actualizado_en: datetime


class ConversacionDetalleSalida(ConversacionResumenSalida):
    mensajes: list[MensajeHistorialSalida]


class EliminarConversacionSalida(BaseModel):
    mensaje: str
