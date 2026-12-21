"""Casos de uso RF-57 + RF-58 + RF-61 + RF-63: listar, detalle, eventos SSE y estado de cola."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from tiluchi.orquestacion_procesos.domain.entidades import EtapaProceso, Proceso
from tiluchi.orquestacion_procesos.domain.puertos import (
    DisponibilidadIAPort,
    RepositorioProcesosPort,
)
from tiluchi.proyectos_estudio import api as proyectos_api
from tiluchi.shared.domain.enums import JobStatus
from tiluchi.shared.domain.errores import ForbiddenError, NotFoundError, ValidationError


@dataclass(frozen=True)
class DetalleProceso:
    proceso: Proceso
    etapas: list[EtapaProceso]
    posicion_cola: int | None


@dataclass(frozen=True)
class ResumenCola:
    pendientes: int
    gpu_ocupada: bool
    ia_disponible: bool
    detalle: str


class ServicioConsultarProcesos:
    def __init__(
        self,
        *,
        procesos: RepositorioProcesosPort,
        disponibilidad_ia: DisponibilidadIAPort | None = None,
    ) -> None:
        self._procesos = procesos
        self._disponibilidad_ia = disponibilidad_ia

    def _ia_local_encendida(self) -> bool:
        if self._disponibilidad_ia is None:
            return True
        try:
            return bool(self._disponibilidad_ia.servidor_modelos_disponible())
        except Exception:
            return False

    def listar_de_proyecto(
        self,
        proyecto_id: str,
        usuario_id: str,
        *,
        estado: str | None = None,
    ) -> list[DetalleProceso]:
        proyectos_api.verificar_propiedad(proyecto_id, usuario_id)
        estado_enum: JobStatus | None = None
        if estado:
            try:
                estado_enum = JobStatus(estado)
            except ValueError as exc:
                raise ValidationError(f"Estado inválido: '{estado}'.", code="INVALID_STATUS") from exc
        lista = self._procesos.listar_por_proyecto(proyecto_id, estado=estado_enum)
        return [
            DetalleProceso(
                proceso=p,
                etapas=self._procesos.listar_etapas(p.id),
                posicion_cola=self._procesos.posicion_en_cola(p.id),
            )
            for p in lista
        ]

    def obtener_detalle(self, proceso_id: str, usuario_id: str) -> DetalleProceso:
        proceso = self._procesos.buscar_por_id(proceso_id)
        if proceso is None:
            raise NotFoundError("Proceso no encontrado.", code="JOB_NOT_FOUND")
        if proceso.usuario_id != usuario_id:
            raise ForbiddenError("No tienes permiso sobre este proceso.", code="JOB_FORBIDDEN")
        return DetalleProceso(
            proceso=proceso,
            etapas=self._procesos.listar_etapas(proceso.id),
            posicion_cola=self._procesos.posicion_en_cola(proceso.id),
        )

    def instantanea_sse(self, proceso_id: str, usuario_id: str) -> tuple[dict[str, Any], bool]:
        det = self.obtener_detalle(proceso_id, usuario_id)
        p = det.proceso
        payload = {
            "id": p.id,
            "estado": p.estado.value,
            "progreso": p.progreso,
            "etapa_actual": p.etapa_actual,
            "posicion_cola": det.posicion_cola,
            "tiempo_estimado_segundos": p.tiempo_estimado_segundos,
            "mensaje_error": p.mensaje_error,
            "resultado": p.resultado,
            "etapas": [
                {
                    "nombre": e.nombre,
                    "orden": e.orden,
                    "estado": e.estado.value,
                    "progreso": e.progreso,
                    "mensaje": e.mensaje,
                }
                for e in det.etapas
            ],
        }
        cerrar = p.estado.is_terminal or p.estado == JobStatus.WAITING_USER
        return payload, cerrar

    def estado_cola(self) -> ResumenCola:
        pendientes = self._procesos.contar_pendientes()
        gpu_ocupada = self._procesos.hay_gpu_activa()
        encendida = self._ia_local_encendida()
        if not encendida:
            detalle = (
                "La IA local está apagada: los procesos que usan GPU esperan en la cola "
                "y empiezan solos cuando se enciende."
            )
        elif gpu_ocupada:
            detalle = "La GPU local está procesando un trabajo en este momento."
        else:
            detalle = "La GPU local está libre y lista para procesar."
        return ResumenCola(
            pendientes=pendientes,
            gpu_ocupada=gpu_ocupada,
            ia_disponible=encendida and not gpu_ocupada,
            detalle=detalle,
        )
