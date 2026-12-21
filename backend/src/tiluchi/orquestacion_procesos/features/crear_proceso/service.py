"""Caso de uso RF-60 + RF-73: crear y encolar un proceso validado mediante RegistroFlujos."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from tiluchi.orquestacion_procesos.domain.entidades import (
    EstadoEtapa,
    EtapaProceso,
    Proceso,
)
from tiluchi.orquestacion_procesos.domain.puertos import (
    LimitesProcesosPort,
    RepositorioProcesosPort,
)
from tiluchi.orquestacion_procesos.domain.registro import RegistroFlujos
from tiluchi.proyectos_estudio import api as proyectos_api
from tiluchi.shared.domain.enums import JobStatus, JobType
from tiluchi.shared.domain.errores import TooManyRequestsError, ValidationError
from tiluchi.shared.domain.eventos import EventoDominio
from tiluchi.shared.domain.puertos import BusEventosPort, RelojPort
from tiluchi.shared.domain.tipos import nuevo_id


@dataclass(frozen=True)
class ResultadoCreacionProceso:
    proceso: Proceso
    etapas: list[EtapaProceso]
    posicion_cola: int | None


class ServicioCrearProceso:
    def __init__(
        self,
        *,
        procesos: RepositorioProcesosPort,
        registro: RegistroFlujos,
        reloj: RelojPort,
        bus: BusEventosPort,
        limites: LimitesProcesosPort | None = None,
    ) -> None:
        self._procesos = procesos
        self._registro = registro
        self._reloj = reloj
        self._bus = bus
        self._limites = limites

    def ejecutar(
        self,
        *,
        proyecto_id: str,
        usuario_id: str,
        tipo: str | JobType,
        entrada: dict[str, Any],
    ) -> ResultadoCreacionProceso:
        proyectos_api.verificar_propiedad(proyecto_id, usuario_id)

        try:
            tipo_enum = tipo if isinstance(tipo, JobType) else JobType(tipo)
        except ValueError as exc:
            raise ValidationError(
                f"Tipo de proceso no soportado: '{tipo}'.", code="INVALID_JOB_TYPE"
            ) from exc

        limite_simultaneos = (
            self._limites.max_procesos_simultaneos(usuario_id) if self._limites else 3
        )
        activos = self._procesos.contar_activos_usuario(usuario_id)
        if activos >= limite_simultaneos:
            raise TooManyRequestsError(
                f"Alcanzaste el límite de {limite_simultaneos} proceso(s) simultáneo(s).",
                code="CONCURRENT_JOBS_LIMIT",
            )

        flujo = self._registro.obtener(tipo_enum)
        entrada_validada, activos_ref = flujo.validar(proyecto_id, usuario_id, dict(entrada))
        pasos = list(flujo.pasos())
        if not pasos:
            raise ValidationError(
                f"El flujo '{tipo_enum.value}' no tiene pasos definidos.",
                code="EMPTY_FLOW",
            )

        ahora = self._reloj.ahora()
        proceso_id = nuevo_id()
        estimado = sum(max(1, int(p.duracion_estimada_segundos)) for p in pasos)
        proceso = self._procesos.guardar(
            Proceso(
                id=proceso_id,
                proyecto_id=proyecto_id,
                usuario_id=usuario_id,
                tipo=tipo_enum,
                estado=JobStatus.PENDING,
                progreso=0,
                paso_actual=0,
                etapa_actual=pasos[0].nombre,
                requiere_gpu=bool(flujo.requiere_gpu),
                entrada=entrada_validada,
                estado_intermedio={},
                resultado=None,
                activos_referenciados=list(dict.fromkeys(activos_ref)),
                mensaje_error=None,
                codigo_error=None,
                intentos=0,
                max_intentos=3,
                tiempo_estimado_segundos=estimado,
                iniciado_en=None,
                completado_en=None,
                creado_en=ahora,
                actualizado_en=ahora,
            )
        )
        etapas = self._procesos.guardar_etapas(
            [
                EtapaProceso(
                    id=nuevo_id(),
                    proceso_id=proceso.id,
                    nombre=paso.nombre,
                    orden=idx,
                    estado=EstadoEtapa.PENDING,
                    progreso=0,
                )
                for idx, paso in enumerate(pasos)
            ]
        )
        posicion = self._procesos.posicion_en_cola(proceso.id)
        self._bus.publicar(
            EventoDominio(
                nombre="procesos.creado",
                usuario_id=usuario_id,
                recurso_tipo="proceso",
                recurso_id=proceso.id,
                datos={"proyecto_id": proyecto_id, "tipo": tipo_enum.value},
            )
        )
        return ResultadoCreacionProceso(
            proceso=proceso, etapas=etapas, posicion_cola=posicion
        )
