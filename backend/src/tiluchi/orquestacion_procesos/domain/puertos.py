"""Puertos de dominio de orquestacion_procesos (Strategy OCP + Repositorio + Límites)."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from typing import Any, Protocol

from tiluchi.orquestacion_procesos.domain.entidades import (
    ContextoProceso,
    EtapaProceso,
    Proceso,
)
from tiluchi.shared.domain.enums import JobStatus, JobType


class PasoProceso(Protocol):
    """Unidad atómica ejecutable dentro de un flujo de proceso."""

    nombre: str
    requiere_gpu: bool
    duracion_estimada_segundos: int

    def ejecutar(self, contexto: ContextoProceso) -> None: ...


class FlujoProceso(Protocol):
    """Estrategia registrada por cada módulo creativo (Regla 7 · OCP)."""

    tipo: JobType
    requiere_gpu: bool

    def validar(
        self, proyecto_id: str, usuario_id: str, entrada: dict[str, Any]
    ) -> tuple[dict[str, Any], list[str]]: ...

    def pasos(self) -> Sequence[PasoProceso]: ...


class DisponibilidadIAPort(Protocol):
    """¿Está encendido el servidor de modelos de ia-local? (solo se consulta antes de tomar un proceso)."""

    def servidor_modelos_disponible(self) -> bool: ...


class RepositorioProcesosPort(Protocol):
    def buscar_por_id(self, proceso_id: str) -> Proceso | None: ...
    def listar_por_proyecto(
        self, proyecto_id: str, *, estado: JobStatus | None = None
    ) -> list[Proceso]: ...
    def listar_todos(
        self,
        *,
        estado: JobStatus | None = None,
        offset: int = 0,
        limite: int = 50,
    ) -> tuple[list[Proceso], int]: ...
    def listar_recientes_usuario(self, usuario_id: str, limite: int = 10) -> list[Proceso]: ...
    def guardar(self, proceso: Proceso) -> Proceso: ...
    def guardar_etapas(self, etapas: list[EtapaProceso]) -> list[EtapaProceso]: ...
    def listar_etapas(self, proceso_id: str) -> list[EtapaProceso]: ...
    def reclamar_siguiente_pendiente(
        self, ahora: datetime, *, permitir_gpu: bool = True
    ) -> Proceso | None: ...
    def recuperar_abandonados(self, limite_fecha: datetime, ahora: datetime) -> int: ...
    def registrar_heartbeat(self, proceso_id: str, ahora: datetime) -> None: ...
    def posicion_en_cola(self, proceso_id: str) -> int | None: ...
    def hay_gpu_activa(self) -> bool: ...
    def contar_pendientes(self) -> int: ...
    def contar_activos_usuario(self, usuario_id: str) -> int: ...
    def contar_completados_usuario(self, usuario_id: str) -> int: ...
    def contar_activos_por_proyectos(self, proyecto_ids: list[str]) -> dict[str, int]: ...
    def activo_esta_en_uso(self, activo_id: str) -> bool: ...
    def eliminar_de_proyecto(self, proyecto_id: str) -> int: ...


class LimitesProcesosPort(Protocol):
    """Puerto registrado desde config/contenedor.py para limitar concurrencia por usuario (RF-73)."""

    def max_procesos_simultaneos(self, usuario_id: str) -> int: ...
