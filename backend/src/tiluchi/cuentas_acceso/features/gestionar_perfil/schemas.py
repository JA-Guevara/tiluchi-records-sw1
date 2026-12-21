from datetime import datetime

from pydantic import BaseModel, Field


class PerfilSalida(BaseModel):
    id: str
    correo: str
    nombre: str | None
    telefono: str | None
    rol: str
    activo: bool
    creado_en: datetime


class ActualizarPerfilEntrada(BaseModel):
    nombre: str | None = Field(default=None, max_length=120)
    telefono: str | None = Field(default=None, max_length=30)


class CambiarPasswordEntrada(BaseModel):
    contrasena_actual: str = Field(min_length=1, max_length=128)
    nueva_contrasena: str = Field(min_length=8, max_length=128)


class MensajeSalida(BaseModel):
    mensaje: str
