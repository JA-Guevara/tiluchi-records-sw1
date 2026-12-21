from datetime import datetime
from typing import Any

from pydantic import BaseModel


class RegistroAuditoriaSalida(BaseModel):
    id: str
    evento: str
    usuario_id: str | None
    recurso_tipo: str | None
    recurso_id: str | None
    datos: dict[str, Any]
    creado_en: datetime | None


class ListaAuditoriaSalida(BaseModel):
    items: list[RegistroAuditoriaSalida]
    total: int
    pagina: int
    tamano: int
