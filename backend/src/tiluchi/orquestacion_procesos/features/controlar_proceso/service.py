"""Casos de uso RF-59 + RF-62 + WAITING_USER: cancelar, reintentar y aprobar/reanudar."""

from __future__ import annotations

from typing import Any

from tiluchi.orquestacion_procesos.domain.entidades import EstadoEtapa, Proceso
from tiluchi.orquestacion_procesos.domain.puertos import RepositorioProcesosPort
from tiluchi.shared.domain.errores import ForbiddenError, NotFoundError
from tiluchi.shared.domain.eventos import EventoDominio
from tiluchi.shared.domain.puertos import BusEventosPort, RelojPort


class ServicioControlarProceso:
    def __init__(
        self,
        *,
        procesos: RepositorioProcesosPort,
        reloj: RelojPort,
        bus: BusEventosPort,
    ) -> None:
        self._procesos = procesos
        self._reloj = reloj
        self._bus = bus

    def _obtener_propio(self, proceso_id: str, usuario_id: str) -> Proceso:
        proceso = self._procesos.buscar_por_id(proceso_id)
        if proceso is None:
            raise NotFoundError("Proceso no encontrado.", code="JOB_NOT_FOUND")
        if proceso.usuario_id != usuario_id:
            raise ForbiddenError("No tienes permiso sobre este proceso.", code="JOB_FORBIDDEN")
        return proceso

    def cancelar(self, proceso_id: str, usuario_id: str) -> Proceso:
        proceso = self._obtener_propio(proceso_id, usuario_id)
        ahora = self._reloj.ahora()
        proceso.cancelar(ahora)
        guardado = self._procesos.guardar(proceso)

        etapas = self._procesos.listar_etapas(proceso.id)
        for etapa in etapas:
            if etapa.estado in {EstadoEtapa.PENDING, EstadoEtapa.PROCESSING, EstadoEtapa.WAITING_USER}:
                etapa.estado = EstadoEtapa.CANCELLED
                etapa.completada_en = ahora
        if etapas:
            self._procesos.guardar_etapas(etapas)

        self._bus.publicar(
            EventoDominio(
                nombre="procesos.cancelado",
                usuario_id=usuario_id,
                recurso_tipo="proceso",
                recurso_id=guardado.id,
                datos={"proyecto_id": guardado.proyecto_id, "tipo": guardado.tipo.value},
            )
        )
        return guardado

    def reintentar(self, proceso_id: str, usuario_id: str) -> Proceso:
        proceso = self._obtener_propio(proceso_id, usuario_id)
        ahora = self._reloj.ahora()
        proceso.preparar_reintento(ahora)
        guardado = self._procesos.guardar(proceso)

        etapas = self._procesos.listar_etapas(proceso.id)
        for etapa in etapas:
            if etapa.orden >= proceso.paso_actual:
                etapa.estado = EstadoEtapa.PENDING
                etapa.progreso = 0
                etapa.mensaje = None
                etapa.completada_en = None
        if etapas:
            self._procesos.guardar_etapas(etapas)

        self._bus.publicar(
            EventoDominio(
                nombre="procesos.reintentado",
                usuario_id=usuario_id,
                recurso_tipo="proceso",
                recurso_id=guardado.id,
            )
        )
        return guardado

    def aprobar_y_reanudar(
        self,
        proceso_id: str,
        usuario_id: str,
        *,
        datos_usuario: dict[str, Any] | None = None,
    ) -> Proceso:
        proceso = self._obtener_propio(proceso_id, usuario_id)
        ahora = self._reloj.ahora()
        proceso.reanudar_desde_usuario(dict(datos_usuario or {}), ahora)
        guardado = self._procesos.guardar(proceso)

        etapas = self._procesos.listar_etapas(proceso.id)
        for etapa in etapas:
            if etapa.estado == EstadoEtapa.WAITING_USER:
                etapa.estado = EstadoEtapa.COMPLETED
                etapa.progreso = 100
                etapa.completada_en = ahora
        if etapas:
            self._procesos.guardar_etapas(etapas)

        self._bus.publicar(
            EventoDominio(
                nombre="procesos.reanudado",
                usuario_id=usuario_id,
                recurso_tipo="proceso",
                recurso_id=guardado.id,
            )
        )
        return guardado
