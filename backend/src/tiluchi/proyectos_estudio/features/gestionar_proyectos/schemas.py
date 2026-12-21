from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

OrdenProyectos = Literal[
    "actualizado_desc",
    "actualizado_asc",
    "creado_desc",
    "creado_asc",
    "nombre_asc",
    "nombre_desc",
]


class CrearProyectoEntrada(BaseModel):
    titulo: str = Field(min_length=1, max_length=150)
    descripcion: str | None = Field(default=None, max_length=2000)


class ActualizarProyectoEntrada(BaseModel):
    titulo: str | None = Field(default=None, min_length=1, max_length=150)
    descripcion: str | None = Field(default=None, max_length=2000)
    portada_activo_id: str | None = None


class ProyectoSalida(BaseModel):
    id: str
    usuario_id: str
    titulo: str
    descripcion: str | None
    portada_activo_id: str | None
    creado_en: datetime
    actualizado_en: datetime


class ListaProyectosSalida(BaseModel):
    items: list[ProyectoSalida]
    total: int
    pagina: int
    tamano: int


class EliminarProyectoSalida(BaseModel):
    mensaje: str
