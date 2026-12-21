"""Caso de uso del worker (sin HTTP): ejecutar pasos de un flujo con progreso y recuperación."""

from __future__ import annotations

import logging
from datetime import timedelta
from threading import Event, Thread

from tiluchi.orquestacion_procesos.domain.entidades import (
    ContextoProceso,
    EstadoEtapa,
    EtapaProceso,
    PausaEsperandoUsuario,
    Proceso,
    ProcesoCanceladoSignal,
)
from tiluchi.orquestacion_procesos.domain.puertos import (
    DisponibilidadIAPort,
    RepositorioProcesosPort,
)
from tiluchi.orquestacion_procesos.domain.registro import RegistroFlujos
from tiluchi.shared.domain.enums import JobStatus
from tiluchi.shared.domain.errores import (
    DomainError,
    ExternalGatewayError,
    ServiceUnavailableError,
)
from tiluchi.shared.domain.eventos import EventoDominio
from tiluchi.shared.domain.puertos import BusEventosPort, RelojPort
from tiluchi.shared.domain.tipos import nuevo_id

_CODIGOS_IA_APAGADA = frozenset({"AI_UNREACHABLE", "LLM_UNAVAILABLE"})
_CODIGOS_PERMANENTES = frozenset({"AI_MODEL_UNAVAILABLE"})


class ServicioEjecutarProcesos:
    def __init__(
        self,
        *,
        procesos: RepositorioProcesosPort,
        registro: RegistroFlujos,
        reloj: RelojPort,
        bus: BusEventosPort,
        disponibilidad_ia: DisponibilidadIAPort | None = None,
    ) -> None:
        self._procesos = procesos
        self._registro = registro
        self._reloj = reloj
        self._bus = bus
        self._disponibilidad_ia = disponibilidad_ia

    def ia_local_disponible(self) -> bool:
        if self._disponibilidad_ia is None:
            return True
        try:
            return bool(self._disponibilidad_ia.servidor_modelos_disponible())
        except Exception:
            return False

    def recuperar_abandonados(self, *, minutos_inactivo: int = 20) -> int:
        ahora = self._reloj.ahora()
        limite = ahora - timedelta(minutes=minutos_inactivo)
        return self._procesos.recuperar_abandonados(limite, ahora)

    def procesar_siguiente(self) -> Proceso | None:
        ahora = self._reloj.ahora()
        # Automático: si la IA local está apagada, los procesos de GPU esperan en la cola.
        proceso = self._procesos.reclamar_siguiente_pendiente(
            ahora, permitir_gpu=self.ia_local_disponible()
        )
        if proceso is None:
            return None
        # Renovar liveness incluso durante una inferencia larga sin progreso.
        detener = Event()

        def heartbeat() -> None:
            while not detener.wait(10):
                try:
                    self._procesos.registrar_heartbeat(proceso.id, self._reloj.ahora())
                except Exception:
                    logging.getLogger(__name__).exception(
                        "No se pudo renovar heartbeat del proceso"
                    )

        hilo = Thread(target=heartbeat, daemon=True, name="tiluchi-heartbeat")
        hilo.start()
        try:
            return self._ejecutar_proceso(proceso)
        finally:
            detener.set()
            hilo.join(timeout=2)

    def _ejecutar_proceso(self, proceso: Proceso) -> Proceso:
        try:
            flujo = self._registro.obtener(proceso.tipo)
            pasos = list(flujo.pasos())
        except DomainError as exc:
            proceso.fallar(mensaje=exc.message, codigo=exc.code, ahora=self._reloj.ahora())
            return self._procesos.guardar(proceso)

        etapas = self._procesos.listar_etapas(proceso.id)
        if not etapas:
            etapas = self._procesos.guardar_etapas(
                [
                    EtapaProceso(
                        id=nuevo_id(),
                        proceso_id=proceso.id,
                        nombre=p.nombre,
                        orden=i,
                        estado=EstadoEtapa.PENDING,
                    )
                    for i, p in enumerate(pasos)
                ]
            )

        total_pasos = max(1, len(pasos))

        def esta_cancelado() -> bool:
            actual = self._procesos.buscar_por_id(proceso.id)
            return actual is None or actual.estado == JobStatus.CANCELLED

        contexto = ContextoProceso(
            proceso_id=proceso.id,
            proyecto_id=proceso.proyecto_id,
            usuario_id=proceso.usuario_id,
            entrada=dict(proceso.entrada),
            estado_intermedio=dict(proceso.estado_intermedio),
            resultado=dict(proceso.resultado or {}),
            _esta_cancelado=esta_cancelado,
        )

        for idx in range(proceso.paso_actual, len(pasos)):
            paso = pasos[idx]
            etapa = etapas[idx] if idx < len(etapas) else None

            if esta_cancelado():
                return self._procesos.buscar_por_id(proceso.id) or proceso

            inicio_paso = self._reloj.ahora()
            proceso.paso_actual = idx
            proceso.etapa_actual = paso.nombre
            proceso.progreso = int((idx / total_pasos) * 100)
            proceso.actualizado_en = inicio_paso
            self._procesos.guardar(proceso)

            if etapa is not None:
                etapa.estado = EstadoEtapa.PROCESSING
                etapa.iniciada_en = inicio_paso
                etapa.progreso = 5
                self._procesos.guardar_etapas([etapa])

            def reportar(pct_paso: int, mensaje: str | None = None) -> None:
                if esta_cancelado():
                    raise ProcesoCanceladoSignal()
                base = (idx / total_pasos) * 100.0
                aporte = (max(0, min(100, pct_paso)) / 100.0) * (100.0 / total_pasos)
                proceso.progreso = min(99, int(base + aporte))
                proceso.actualizado_en = self._reloj.ahora()
                self._procesos.guardar(proceso)
                if etapa is not None:
                    etapa.progreso = max(0, min(100, pct_paso))
                    if mensaje:
                        etapa.mensaje = mensaje
                    self._procesos.guardar_etapas([etapa])

            contexto._reportar = reportar

            try:
                paso.ejecutar(contexto)
                if esta_cancelado():
                    raise ProcesoCanceladoSignal()
            except ProcesoCanceladoSignal:
                return self._procesos.buscar_por_id(proceso.id) or proceso
            except PausaEsperandoUsuario as pausa:
                momento = self._reloj.ahora()
                progreso_pausa = min(95, int(((idx + 1) / total_pasos) * 100))
                proceso.estado_intermedio = dict(contexto.estado_intermedio)
                proceso.pausar_para_usuario(
                    siguiente_paso=idx + 1,
                    etapa=paso.nombre,
                    progreso=progreso_pausa,
                    datos_revision=pausa.datos_revision,
                    ahora=momento,
                )
                guardado = self._procesos.guardar(proceso)
                if etapa is not None:
                    etapa.estado = EstadoEtapa.WAITING_USER
                    etapa.progreso = 100
                    etapa.mensaje = pausa.mensaje
                    self._procesos.guardar_etapas([etapa])
                self._bus.publicar(
                    EventoDominio(
                        nombre="procesos.esperando_usuario",
                        usuario_id=proceso.usuario_id,
                        recurso_tipo="proceso",
                        recurso_id=proceso.id,
                        datos={
                            "etapa": paso.nombre,
                            "mensaje": pausa.mensaje,
                            "proyecto_id": proceso.proyecto_id,
                            "tipo": proceso.tipo.value,
                        },
                    )
                )
                return guardado
            except (ServiceUnavailableError, ExternalGatewayError) as err_trans:
                momento = self._reloj.ahora()
                proceso.estado_intermedio = dict(contexto.estado_intermedio)
                if err_trans.code in _CODIGOS_IA_APAGADA:
                    # La IA se apagó a mitad del proceso: vuelve a la cola sin gastar un intento.
                    proceso.intentos = max(0, proceso.intentos - 1)
                proceso.fallar(
                    mensaje=err_trans.message,
                    codigo=err_trans.code,
                    ahora=momento,
                    # Un modelo no instalado no se arregla reintentando: falla con su mensaje.
                    reencolar_si_transitorio=err_trans.code not in _CODIGOS_PERMANENTES,
                )
                guardado = self._procesos.guardar(proceso)
                if etapa is not None:
                    etapa.estado = (
                        EstadoEtapa.PENDING
                        if guardado.estado == JobStatus.PENDING
                        else EstadoEtapa.FAILED
                    )
                    etapa.mensaje = err_trans.message
                    self._procesos.guardar_etapas([etapa])
                if guardado.estado == JobStatus.FAILED:
                    self._publicar_fallo(guardado)
                return guardado
            except DomainError as err_dom:
                momento = self._reloj.ahora()
                proceso.estado_intermedio = dict(contexto.estado_intermedio)
                proceso.fallar(mensaje=err_dom.message, codigo=err_dom.code, ahora=momento)
                guardado = self._procesos.guardar(proceso)
                if etapa is not None:
                    etapa.estado = EstadoEtapa.FAILED
                    etapa.mensaje = err_dom.message
                    etapa.completada_en = momento
                    self._procesos.guardar_etapas([etapa])
                self._publicar_fallo(guardado)
                return guardado
            except Exception as err_inesperado:
                momento = self._reloj.ahora()
                proceso.estado_intermedio = dict(contexto.estado_intermedio)
                proceso.fallar(
                    mensaje=f"Error interno ejecutando {paso.nombre}: {err_inesperado}",
                    codigo="UNEXPECTED_STEP_ERROR",
                    ahora=momento,
                )
                guardado = self._procesos.guardar(proceso)
                if etapa is not None:
                    etapa.estado = EstadoEtapa.FAILED
                    etapa.mensaje = str(err_inesperado)
                    etapa.completada_en = momento
                    self._procesos.guardar_etapas([etapa])
                self._publicar_fallo(guardado)
                return guardado

            fin_paso = self._reloj.ahora()
            proceso.estado_intermedio = dict(contexto.estado_intermedio)
            proceso.resultado = dict(contexto.resultado)
            proceso.paso_actual = idx + 1
            proceso.progreso = min(99, int(((idx + 1) / total_pasos) * 100))
            proceso.actualizado_en = fin_paso
            self._procesos.guardar(proceso)
            if etapa is not None:
                etapa.estado = EstadoEtapa.COMPLETED
                etapa.progreso = 100
                etapa.completada_en = fin_paso
                self._procesos.guardar_etapas([etapa])

        if esta_cancelado():
            return self._procesos.buscar_por_id(proceso.id) or proceso

        momento_fin = self._reloj.ahora()
        proceso.completar(contexto.resultado, momento_fin)
        guardado = self._procesos.guardar(proceso)
        self._bus.publicar(
            EventoDominio(
                nombre="procesos.completado",
                usuario_id=guardado.usuario_id,
                recurso_tipo="proceso",
                recurso_id=guardado.id,
                datos={"proyecto_id": guardado.proyecto_id, "tipo": guardado.tipo.value},
            )
        )
        return guardado

    def _publicar_fallo(self, proceso: Proceso) -> None:
        self._bus.publicar(
            EventoDominio(
                nombre="procesos.fallido",
                usuario_id=proceso.usuario_id,
                recurso_tipo="proceso",
                recurso_id=proceso.id,
                datos={
                    "proyecto_id": proceso.proyecto_id,
                    "tipo": proceso.tipo.value,
                    "codigo_error": proceso.codigo_error,
                    "mensaje_error": proceso.mensaje_error,
                },
            )
        )
