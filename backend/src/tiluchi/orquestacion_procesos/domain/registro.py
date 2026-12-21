"""Registro abierto-cerrado (OCP) de flujos creativos."""

from __future__ import annotations

from tiluchi.orquestacion_procesos.domain.puertos import FlujoProceso
from tiluchi.shared.domain.enums import JobType
from tiluchi.shared.domain.errores import ValidationError


class RegistroFlujos:
    def __init__(self) -> None:
        self._flujos: dict[JobType, FlujoProceso] = {}

    def registrar(self, flujo: FlujoProceso) -> None:
        self._flujos[flujo.tipo] = flujo

    def obtener(self, tipo: JobType) -> FlujoProceso:
        flujo = self._flujos.get(tipo)
        if flujo is None:
            raise ValidationError(
                f"No hay flujo registrado para el tipo de proceso '{tipo.value}'.",
                code="JOB_FLOW_NOT_REGISTERED",
            )
        return flujo

    def tipos_registrados(self) -> list[JobType]:
        return list(self._flujos.keys())
