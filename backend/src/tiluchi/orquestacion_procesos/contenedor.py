"""Contenedor local del módulo orquestacion_procesos."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session, sessionmaker

from tiluchi.orquestacion_procesos.domain.puertos import (
    DisponibilidadIAPort,
    FlujoProceso,
    LimitesProcesosPort,
    RepositorioProcesosPort,
)
from tiluchi.orquestacion_procesos.domain.registro import RegistroFlujos
from tiluchi.orquestacion_procesos.features.consultar_procesos.service import (
    ServicioConsultarProcesos,
)
from tiluchi.orquestacion_procesos.features.controlar_proceso.service import (
    ServicioControlarProceso,
)
from tiluchi.orquestacion_procesos.features.crear_proceso.service import ServicioCrearProceso
from tiluchi.orquestacion_procesos.features.ejecutar_procesos.service import (
    ServicioEjecutarProcesos,
)
from tiluchi.orquestacion_procesos.infrastructure.repositorios import RepositorioProcesosSql
from tiluchi.shared.domain.puertos import BusEventosPort, RelojPort


@dataclass
class EstadoOrquestacionProcesos:
    procesos: RepositorioProcesosPort
    registro: RegistroFlujos
    reloj: RelojPort
    bus: BusEventosPort
    limites: LimitesProcesosPort | None = None
    disponibilidad_ia: DisponibilidadIAPort | None = None


_estado: EstadoOrquestacionProcesos | None = None


def configurar(
    *,
    fabrica_sesiones: sessionmaker[Session],
    reloj: RelojPort,
    bus: BusEventosPort,
    limites: LimitesProcesosPort | None = None,
) -> EstadoOrquestacionProcesos:
    global _estado
    _estado = EstadoOrquestacionProcesos(
        procesos=RepositorioProcesosSql(fabrica_sesiones),
        registro=RegistroFlujos(),
        reloj=reloj,
        bus=bus,
        limites=limites,
    )
    return _estado


def establecer_limites(limites: LimitesProcesosPort) -> None:
    obtener_estado().limites = limites


def establecer_disponibilidad_ia(disponibilidad: DisponibilidadIAPort | None) -> None:
    obtener_estado().disponibilidad_ia = disponibilidad


def registrar_flujo(flujo: FlujoProceso) -> None:
    obtener_estado().registro.registrar(flujo)


def obtener_estado() -> EstadoOrquestacionProcesos:
    if _estado is None:
        raise RuntimeError("El módulo orquestacion_procesos no ha sido configurado.")
    return _estado


def servicio_crear_proceso() -> ServicioCrearProceso:
    e = obtener_estado()
    return ServicioCrearProceso(
        procesos=e.procesos,
        registro=e.registro,
        reloj=e.reloj,
        bus=e.bus,
        limites=e.limites,
    )


def servicio_consultar_procesos() -> ServicioConsultarProcesos:
    e = obtener_estado()
    return ServicioConsultarProcesos(procesos=e.procesos, disponibilidad_ia=e.disponibilidad_ia)


def servicio_controlar_proceso() -> ServicioControlarProceso:
    e = obtener_estado()
    return ServicioControlarProceso(
        procesos=e.procesos,
        reloj=e.reloj,
        bus=e.bus,
    )


def servicio_ejecutar_procesos() -> ServicioEjecutarProcesos:
    e = obtener_estado()
    return ServicioEjecutarProcesos(
        procesos=e.procesos,
        registro=e.registro,
        reloj=e.reloj,
        bus=e.bus,
        disponibilidad_ia=e.disponibilidad_ia,
    )
