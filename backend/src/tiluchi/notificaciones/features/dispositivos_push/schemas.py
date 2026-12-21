from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class ConfiguracionPushSalida(BaseModel):
    canales_activos: list[str]
    clave_publica_web_push: str | None


class RegistrarDispositivoEntrada(BaseModel):
    canal: Literal["WEB_PUSH", "FCM"]
    destino: str = Field(..., min_length=10, max_length=2048, description="Endpoint Web Push o token FCM")
    p256dh: str | None = Field(None, max_length=200)
    auth: str | None = Field(None, max_length=100)
    plataforma: str | None = Field(None, max_length=30)
    nombre: str | None = Field(None, max_length=120)


class BajaDispositivoEntrada(BaseModel):
    destino: str = Field(..., min_length=10, max_length=2048)


class DispositivoSalida(BaseModel):
    id: str
    canal: str
    plataforma: str | None
    nombre: str | None
    creado_en: datetime
    ultimo_uso_en: datetime | None


class PruebaSalida(BaseModel):
    dispositivos: int
