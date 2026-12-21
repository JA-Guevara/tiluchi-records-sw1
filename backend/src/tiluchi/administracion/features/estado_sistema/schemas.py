from datetime import datetime
from typing import Any

from pydantic import BaseModel


class EstadoSistemaSalida(BaseModel):
    servidor_modelos: dict[str, Any]
    modelos: list[dict[str, Any]]
    ollama: dict[str, Any]
    cola: dict[str, Any]


class ProcesoAdminSalida(BaseModel):
    id: str
    proyecto_id: str
    usuario_id: str
    tipo: str
    estado: str
    progreso: int
    etapa_actual: str | None
    mensaje_error: str | None
    creado_en: datetime
    actualizado_en: datetime


class ListaProcesosAdminSalida(BaseModel):
    items: list[ProcesoAdminSalida]
    total: int
    pagina: int
    tamano: int
