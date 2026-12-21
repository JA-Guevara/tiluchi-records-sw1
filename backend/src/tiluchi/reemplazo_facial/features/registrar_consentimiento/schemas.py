from datetime import datetime

from pydantic import BaseModel, Field


class RegistrarConsentimientoEntrada(BaseModel):
    aceptado: bool = True
    texto_consentimiento: str | None = Field(default=None, max_length=2000)


class ConsentimientoSalida(BaseModel):
    id: str
    proyecto_id: str
    aceptado: bool
    vigente: bool
    texto_consentimiento: str
    ip: str | None
    user_agent: str | None
    activos_asociados: list[str]
    revocado_en: datetime | None
    creado_en: datetime | None


class TextoConsentimientoSalida(BaseModel):
    texto_oficial: str
