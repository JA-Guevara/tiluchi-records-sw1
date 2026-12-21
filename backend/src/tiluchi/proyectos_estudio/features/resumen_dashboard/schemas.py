from datetime import datetime
from typing import Any

from pydantic import BaseModel


class ProyectoResumenSalida(BaseModel):
    id: str
    titulo: str
    descripcion: str | None
    portada_activo_id: str | None
    actualizado_en: datetime
    total_activos: int
    procesos_activos: int


class ResumenDashboardSalida(BaseModel):
    total_proyectos: int
    total_activos: int
    procesos_activos: int
    procesos_completados: int
    proyectos_recientes: list[ProyectoResumenSalida]
    resultados_recientes: list[dict[str, Any]]
    procesos_recientes: list[dict[str, Any]]
