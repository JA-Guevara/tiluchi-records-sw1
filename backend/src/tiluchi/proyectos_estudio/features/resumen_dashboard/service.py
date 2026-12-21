"""Caso de uso RF-12: resumen agregado del panel sin consultas N+1."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from tiluchi.proyectos_estudio.domain.entidades import MetricasDashboard, Proyecto
from tiluchi.proyectos_estudio.domain.puertos import (
    ProveedorMetricasDashboardPort,
    RepositorioProyectosPort,
)


@dataclass(frozen=True)
class ItemProyectoResumen:
    proyecto: Proyecto
    total_activos: int
    procesos_activos: int


@dataclass(frozen=True)
class ResultadoResumenDashboard:
    total_proyectos: int
    total_activos: int
    procesos_activos: int
    procesos_completados: int
    proyectos_recientes: list[ItemProyectoResumen]
    resultados_recientes: list[dict[str, Any]]
    procesos_recientes: list[dict[str, Any]]


class ServicioResumenDashboard:
    def __init__(
        self,
        *,
        proyectos: RepositorioProyectosPort,
        metricas: ProveedorMetricasDashboardPort | None = None,
    ) -> None:
        self._proyectos = proyectos
        self._metricas = metricas

    def ejecutar(self, usuario_id: str) -> ResultadoResumenDashboard:
        recientes, total_proyectos = self._proyectos.listar_de_usuario(
            usuario_id, ordenar_por="actualizado_desc", offset=0, limite=10
        )
        todos_ids = self._proyectos.listar_ids_de_usuario(usuario_id)
        metricas = (
            self._metricas.obtener_metricas(usuario_id, todos_ids)
            if self._metricas is not None
            else MetricasDashboard()
        )
        items = [
            ItemProyectoResumen(
                proyecto=p,
                total_activos=metricas.conteo_por_proyecto.get(p.id, {}).get("activos", 0),
                procesos_activos=metricas.conteo_por_proyecto.get(p.id, {}).get(
                    "procesos_activos", 0
                ),
            )
            for p in recientes
        ]
        return ResultadoResumenDashboard(
            total_proyectos=total_proyectos,
            total_activos=metricas.total_activos,
            procesos_activos=metricas.procesos_activos,
            procesos_completados=metricas.procesos_completados,
            proyectos_recientes=items,
            resultados_recientes=metricas.resultados_recientes,
            procesos_recientes=metricas.procesos_recientes,
        )
