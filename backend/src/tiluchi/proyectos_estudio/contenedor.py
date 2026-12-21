"""Contenedor local del módulo proyectos_estudio."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session, sessionmaker

from tiluchi.proyectos_estudio.domain.puertos import (
    DuplicadorReferenciasProyectoPort,
    LimpiadorProyectoPort,
    ProveedorMetricasDashboardPort,
    RepositorioProyectosPort,
)
from tiluchi.proyectos_estudio.features.duplicar_proyecto.service import ServicioDuplicarProyecto
from tiluchi.proyectos_estudio.features.gestionar_proyectos.service import (
    ServicioGestionarProyectos,
)
from tiluchi.proyectos_estudio.features.resumen_dashboard.service import ServicioResumenDashboard
from tiluchi.proyectos_estudio.infrastructure.repositorios import RepositorioProyectosSql
from tiluchi.shared.domain.puertos import BusEventosPort, RelojPort


@dataclass
class EstadoProyectosEstudio:
    proyectos: RepositorioProyectosPort
    reloj: RelojPort
    bus: BusEventosPort
    metricas: ProveedorMetricasDashboardPort | None = None
    limpiador: LimpiadorProyectoPort | None = None
    duplicador: DuplicadorReferenciasProyectoPort | None = None


_estado: EstadoProyectosEstudio | None = None


def configurar(
    *,
    fabrica_sesiones: sessionmaker[Session],
    reloj: RelojPort,
    bus: BusEventosPort,
    metricas: ProveedorMetricasDashboardPort | None = None,
    limpiador: LimpiadorProyectoPort | None = None,
    duplicador: DuplicadorReferenciasProyectoPort | None = None,
) -> EstadoProyectosEstudio:
    global _estado
    _estado = EstadoProyectosEstudio(
        proyectos=RepositorioProyectosSql(fabrica_sesiones),
        reloj=reloj,
        bus=bus,
        metricas=metricas,
        limpiador=limpiador,
        duplicador=duplicador,
    )
    return _estado


def establecer_adaptadores(
    *,
    metricas: ProveedorMetricasDashboardPort | None = None,
    limpiador: LimpiadorProyectoPort | None = None,
    duplicador: DuplicadorReferenciasProyectoPort | None = None,
) -> None:
    estado = obtener_estado()
    if metricas is not None:
        estado.metricas = metricas
    if limpiador is not None:
        estado.limpiador = limpiador
    if duplicador is not None:
        estado.duplicador = duplicador


def obtener_estado() -> EstadoProyectosEstudio:
    if _estado is None:
        raise RuntimeError("El módulo proyectos_estudio no ha sido configurado.")
    return _estado


def servicio_gestionar_proyectos() -> ServicioGestionarProyectos:
    e = obtener_estado()
    return ServicioGestionarProyectos(
        proyectos=e.proyectos,
        reloj=e.reloj,
        bus=e.bus,
        metricas=e.metricas,
        limpiador=e.limpiador,
    )


def servicio_resumen_dashboard() -> ServicioResumenDashboard:
    e = obtener_estado()
    return ServicioResumenDashboard(
        proyectos=e.proyectos,
        metricas=e.metricas,
    )


def servicio_duplicar_proyecto() -> ServicioDuplicarProyecto:
    e = obtener_estado()
    return ServicioDuplicarProyecto(
        proyectos=e.proyectos,
        reloj=e.reloj,
        duplicador=e.duplicador,
    )
