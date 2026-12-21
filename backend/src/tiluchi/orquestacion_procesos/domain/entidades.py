"""Entidades, máquina de estados y contexto de ejecución de orquestacion_procesos."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any, Callable

from tiluchi.shared.domain.enums import JobStatus, JobType
from tiluchi.shared.domain.errores import ConflictError


class EstadoEtapa(StrEnum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    WAITING_USER = "WAITING_USER"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class PausaEsperandoUsuario(Exception):
    """Señal de dominio emitida por un paso cuando se requiere revisión humana (WAITING_USER)."""

    def __init__(self, mensaje: str, datos_revision: dict[str, Any] | None = None) -> None:
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.datos_revision = dict(datos_revision or {})


class ProcesoCanceladoSignal(Exception):
    """Señal interna lanzada si el usuario cancela el proceso durante su ejecución."""


@dataclass
class EtapaProceso:
    id: str
    proceso_id: str
    nombre: str
    orden: int
    estado: EstadoEtapa
    progreso: int = 0
    mensaje: str | None = None
    iniciada_en: datetime | None = None
    completada_en: datetime | None = None


@dataclass
class Proceso:
    id: str
    proyecto_id: str
    usuario_id: str
    tipo: JobType
    estado: JobStatus
    progreso: int
    paso_actual: int
    etapa_actual: str | None
    requiere_gpu: bool
    entrada: dict[str, Any]
    estado_intermedio: dict[str, Any]
    resultado: dict[str, Any] | None
    activos_referenciados: list[str]
    mensaje_error: str | None
    codigo_error: str | None
    intentos: int
    max_intentos: int
    tiempo_estimado_segundos: int | None
    iniciado_en: datetime | None
    completado_en: datetime | None
    creado_en: datetime
    actualizado_en: datetime

    def iniciar(self, ahora: datetime) -> None:
        if self.estado != JobStatus.PENDING:
            raise ConflictError(
                f"No se puede iniciar un proceso en estado {self.estado.value}.",
                code="INVALID_JOB_TRANSITION",
            )
        self.estado = JobStatus.PROCESSING
        if self.iniciado_en is None:
            self.iniciado_en = ahora
        self.intentos += 1
        self.mensaje_error = None
        self.codigo_error = None
        self.actualizado_en = ahora

    def pausar_para_usuario(
        self,
        *,
        siguiente_paso: int,
        etapa: str,
        progreso: int,
        datos_revision: dict[str, Any],
        ahora: datetime,
    ) -> None:
        if self.estado != JobStatus.PROCESSING:
            raise ConflictError(
                f"Solo un proceso en ejecución puede pausarse para revisión (actual: {self.estado.value}).",
                code="INVALID_JOB_TRANSITION",
            )
        self.estado = JobStatus.WAITING_USER
        self.paso_actual = siguiente_paso
        self.etapa_actual = etapa
        self.progreso = max(0, min(99, progreso))
        self.estado_intermedio = {**self.estado_intermedio, **datos_revision}
        self.actualizado_en = ahora

    def reanudar_desde_usuario(
        self, datos_usuario: dict[str, Any], ahora: datetime
    ) -> None:
        if self.estado != JobStatus.WAITING_USER:
            raise ConflictError(
                "El proceso no está esperando revisión del usuario.",
                code="JOB_NOT_WAITING_USER",
            )
        self.estado_intermedio = {**self.estado_intermedio, **datos_usuario}
        self.estado = JobStatus.PENDING
        self.mensaje_error = None
        self.codigo_error = None
        self.actualizado_en = ahora

    def completar(self, resultado: dict[str, Any], ahora: datetime) -> None:
        if self.estado != JobStatus.PROCESSING:
            raise ConflictError(
                f"No se puede completar un proceso en estado {self.estado.value}.",
                code="INVALID_JOB_TRANSITION",
            )
        self.estado = JobStatus.COMPLETED
        self.progreso = 100
        self.resultado = dict(resultado)
        self.completado_en = ahora
        self.actualizado_en = ahora

    def fallar(
        self,
        *,
        mensaje: str,
        codigo: str,
        ahora: datetime,
        reencolar_si_transitorio: bool = False,
    ) -> None:
        if self.estado.is_terminal:
            return
        self.mensaje_error = mensaje[:1000]
        self.codigo_error = codigo
        self.actualizado_en = ahora
        if reencolar_si_transitorio and self.intentos < self.max_intentos:
            self.estado = JobStatus.PENDING
            return
        self.estado = JobStatus.FAILED
        self.completado_en = ahora

    def cancelar(self, ahora: datetime) -> None:
        if self.estado.is_terminal:
            raise ConflictError(
                f"No se puede cancelar un proceso en estado {self.estado.value}.",
                code="JOB_ALREADY_TERMINAL",
            )
        self.estado = JobStatus.CANCELLED
        self.completado_en = ahora
        self.actualizado_en = ahora

    def preparar_reintento(self, ahora: datetime) -> None:
        if self.estado not in {JobStatus.FAILED, JobStatus.CANCELLED}:
            raise ConflictError(
                "Solo se pueden reintentar procesos fallidos o cancelados.",
                code="JOB_NOT_RETRYABLE",
            )
        self.estado = JobStatus.PENDING
        self.mensaje_error = None
        self.codigo_error = None
        self.completado_en = None
        self.intentos = 0
        self.actualizado_en = ahora


@dataclass
class ContextoProceso:
    proceso_id: str
    proyecto_id: str
    usuario_id: str
    entrada: dict[str, Any]
    estado_intermedio: dict[str, Any] = field(default_factory=dict)
    resultado: dict[str, Any] = field(default_factory=dict)
    _reportar: Callable[[int, str | None], None] | None = None
    _esta_cancelado: Callable[[], bool] | None = None

    def reportar_progreso(self, progreso: int, mensaje: str | None = None) -> None:
        if self._reportar is not None:
            self._reportar(max(0, min(99, progreso)), mensaje)

    def verificar_cancelado(self) -> None:
        if self._esta_cancelado is not None and self._esta_cancelado():
            raise ProcesoCanceladoSignal("Proceso cancelado por el usuario.")
