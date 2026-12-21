"""Puertos de dominio para proyectos_estudio (DIP + ISP)."""

from __future__ import annotations

from typing import Protocol

from tiluchi.proyectos_estudio.domain.entidades import MetricasDashboard, Proyecto


class RepositorioProyectosPort(Protocol):
    def buscar_por_id(self, proyecto_id: str) -> Proyecto | None: ...
    def listar_de_usuario(
        self,
        usuario_id: str,
        *,
        busqueda: str | None = None,
        ordenar_por: str = "actualizado_desc",
        ids_permitidos: set[str] | None = None,
        offset: int = 0,
        limite: int = 50,
    ) -> tuple[list[Proyecto], int]: ...
    def listar_ids_de_usuario(self, usuario_id: str) -> list[str]: ...
    def guardar(self, proyecto: Proyecto) -> Proyecto: ...
    def eliminar(self, proyecto_id: str) -> None: ...


class ProveedorMetricasDashboardPort(Protocol):
    """Puerto registrado en config/contenedor.py para métricas sin acoplar módulos superiores."""

    def obtener_metricas(self, usuario_id: str, proyecto_ids: list[str]) -> MetricasDashboard: ...
    def proyectos_con_tipo_resultado(
        self, usuario_id: str, tipo_resultado: str
    ) -> set[str]: ...


class LimpiadorProyectoPort(Protocol):
    """Puerto registrado en config/contenedor.py para borrado en cascada de activos/procesos."""

    def limpiar_proyecto(self, proyecto_id: str) -> None: ...


class DuplicadorReferenciasProyectoPort(Protocol):
    """Puerto registrado en config/contenedor.py para duplicar referencias de activos (RF-15)."""

    def duplicar_referencias(
        self,
        proyecto_origen_id: str,
        proyecto_destino_id: str,
        usuario_id: str,
    ) -> dict[str, str]: ...
