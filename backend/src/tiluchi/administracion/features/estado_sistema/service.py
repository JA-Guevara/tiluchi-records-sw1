"""Caso de uso RF-72: estado de IA local, modelos descargados, cola y procesos globales."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from tiluchi.administracion.domain.puertos import MonitorIALocalPort
from tiluchi.orquestacion_procesos import api as procesos_api
from tiluchi.shared.domain.enums import JobStatus
from tiluchi.shared.domain.errores import ValidationError
from tiluchi.shared.domain.tipos import Pagina, ParametrosPagina


@dataclass(frozen=True)
class EstadoSistemaCompleto:
    servidor_modelos: dict[str, Any]
    modelos: list[dict[str, Any]]
    ollama: dict[str, Any]
    cola: dict[str, Any]


class ServicioEstadoSistema:
    def __init__(self, *, monitor_ia: MonitorIALocalPort) -> None:
        self._monitor = monitor_ia

    def obtener_estado(self) -> EstadoSistemaCompleto:
        cola = procesos_api.resumen_cola()
        return EstadoSistemaCompleto(
            servidor_modelos=self._monitor.estado_servidor_modelos(),
            modelos=self._monitor.modelos_disponibles(),
            ollama=self._monitor.estado_ollama(),
            cola={
                "pendientes": cola.pendientes,
                "gpu_ocupada": cola.gpu_ocupada,
                "tipos_registrados": cola.tipos_registrados,
            },
        )

    def listar_procesos(
        self, *, estado: str | None = None, pagina: int = 1, tamano: int = 20
    ) -> Pagina[procesos_api.ProcesoDTO]:
        estado_enum: JobStatus | None = None
        if estado:
            try:
                estado_enum = JobStatus(estado)
            except ValueError as exc:
                raise ValidationError(f"Estado inválido: '{estado}'.") from exc
        pag = ParametrosPagina(pagina=pagina, tamano=tamano)
        items, total = procesos_api.listar_todos_procesos(
            estado_filtro=estado_enum, offset=pag.offset, limite=pag.limite
        )
        return Pagina(items=items, total=total, pagina=pag.pagina, tamano=pag.limite)
