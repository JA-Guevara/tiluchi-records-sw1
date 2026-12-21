from datetime import datetime
from typing import Any

from pydantic import BaseModel


class EtapaDetalleSalida(BaseModel):
    id: str
    nombre: str
    orden: int
    estado: str
    progreso: int
    mensaje: str | None
    iniciada_en: datetime | None
    completada_en: datetime | None


class ProcesoDetalleSalida(BaseModel):
    id: str
    proyecto_id: str
    tipo: str
    estado: str
    progreso: int
    paso_actual: int
    etapa_actual: str | None
    requiere_gpu: bool
    posicion_cola: int | None
    tiempo_estimado_segundos: int | None
    entrada: dict[str, Any]
    estado_intermedio: dict[str, Any]
    resultado: dict[str, Any] | None
    mensaje_error: str | None
    codigo_error: str | None
    intentos: int
    etapas: list[EtapaDetalleSalida]
    iniciado_en: datetime | None
    completado_en: datetime | None
    creado_en: datetime
    actualizado_en: datetime


class EstadoColaSalida(BaseModel):
    pendientes: int
    gpu_ocupada: bool
    ia_disponible: bool
    detalle: str
