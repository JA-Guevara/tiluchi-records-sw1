"""Fachada pública de orquestacion_procesos (Regla 4: solo funciones y DTO simples)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, NoReturn

from tiluchi.orquestacion_procesos.contenedor import (
    obtener_estado,
    servicio_controlar_proceso,
    servicio_crear_proceso,
    servicio_ejecutar_procesos,
)
from tiluchi.orquestacion_procesos.contenedor import registrar_flujo as _registrar_flujo
from tiluchi.orquestacion_procesos.domain.entidades import (
    EtapaProceso,
    PausaEsperandoUsuario,
    Proceso,
)
from tiluchi.shared.domain.enums import JobStatus, JobType
from tiluchi.shared.domain.errores import ForbiddenError, NotFoundError


@dataclass(frozen=True)
class EtapaDTO:
    id: str
    nombre: str
    orden: int
    estado: str
    progreso: int
    mensaje: str | None


@dataclass(frozen=True)
class ProcesoDTO:
    id: str
    proyecto_id: str
    usuario_id: str
    tipo: JobType
    estado: JobStatus
    progreso: int
    paso_actual: int
    etapa_actual: str | None
    requiere_gpu: bool
    posicion_cola: int | None
    tiempo_estimado_segundos: int | None
    entrada: dict[str, Any]
    estado_intermedio: dict[str, Any]
    resultado: dict[str, Any] | None
    mensaje_error: str | None
    codigo_error: str | None
    etapas: list[EtapaDTO]
    creado_en: datetime
    actualizado_en: datetime


@dataclass(frozen=True)
class ResumenColaDTO:
    pendientes: int
    gpu_ocupada: bool
    tipos_registrados: list[str]
    ia_local_disponible: bool = True


def _etapa_a_dto(e: EtapaProceso) -> EtapaDTO:
    return EtapaDTO(
        id=e.id,
        nombre=e.nombre,
        orden=e.orden,
        estado=e.estado.value,
        progreso=e.progreso,
        mensaje=e.mensaje,
    )


def _a_dto(p: Proceso, etapas: list[EtapaProceso], posicion: int | None) -> ProcesoDTO:
    return ProcesoDTO(
        id=p.id,
        proyecto_id=p.proyecto_id,
        usuario_id=p.usuario_id,
        tipo=p.tipo,
        estado=p.estado,
        progreso=p.progreso,
        paso_actual=p.paso_actual,
        etapa_actual=p.etapa_actual,
        requiere_gpu=p.requiere_gpu,
        posicion_cola=posicion,
        tiempo_estimado_segundos=p.tiempo_estimado_segundos,
        entrada=dict(p.entrada),
        estado_intermedio=dict(p.estado_intermedio),
        resultado=dict(p.resultado) if p.resultado is not None else None,
        mensaje_error=p.mensaje_error,
        codigo_error=p.codigo_error,
        etapas=[_etapa_a_dto(e) for e in etapas],
        creado_en=p.creado_en,
        actualizado_en=p.actualizado_en,
    )


def pausar_para_revision(mensaje: str, datos_revision: dict[str, Any] | None = None) -> NoReturn:
    """Pausa el flujo actual pasando el proceso a estado WAITING_USER."""
    raise PausaEsperandoUsuario(mensaje, datos_revision=datos_revision)


def registrar_flujo(flujo: Any) -> None:
    _registrar_flujo(flujo)


def crear_proceso(
    *,
    proyecto_id: str,
    usuario_id: str,
    tipo: JobType,
    entrada: dict[str, Any],
) -> ProcesoDTO:
    res = servicio_crear_proceso().ejecutar(
        proyecto_id=proyecto_id,
        usuario_id=usuario_id,
        tipo=tipo,
        entrada=entrada,
    )
    return _a_dto(res.proceso, res.etapas, res.posicion_cola)


def obtener_proceso(proceso_id: str, *, usuario_id: str | None = None) -> ProcesoDTO:
    estado = obtener_estado()
    p = estado.procesos.buscar_por_id(proceso_id)
    if p is None:
        raise NotFoundError("Proceso no encontrado.", code="JOB_NOT_FOUND")
    if usuario_id is not None and p.usuario_id != usuario_id:
        raise ForbiddenError("No tienes permiso sobre este proceso.", code="JOB_FORBIDDEN")
    return _a_dto(p, estado.procesos.listar_etapas(p.id), estado.procesos.posicion_en_cola(p.id))


def actualizar_estado_intermedio(
    proceso_id: str,
    usuario_id: str,
    datos_nuevos: dict[str, Any],
) -> ProcesoDTO:
    estado = obtener_estado()
    p = estado.procesos.buscar_por_id(proceso_id)
    if p is None:
        raise NotFoundError("Proceso no encontrado.", code="JOB_NOT_FOUND")
    if p.usuario_id != usuario_id:
        raise ForbiddenError("No tienes permiso sobre este proceso.", code="JOB_FORBIDDEN")
    p.estado_intermedio = {**p.estado_intermedio, **datos_nuevos}
    p.actualizado_en = estado.reloj.ahora()
    guardado = estado.procesos.guardar(p)
    return _a_dto(
        guardado,
        estado.procesos.listar_etapas(guardado.id),
        estado.procesos.posicion_en_cola(guardado.id),
    )


def reanudar_proceso_esperando(
    proceso_id: str,
    usuario_id: str,
    datos_usuario: dict[str, Any],
) -> ProcesoDTO:
    guardado = servicio_controlar_proceso().aprobar_y_reanudar(
        proceso_id, usuario_id, datos_usuario=datos_usuario
    )
    estado = obtener_estado()
    return _a_dto(
        guardado,
        estado.procesos.listar_etapas(guardado.id),
        estado.procesos.posicion_en_cola(guardado.id),
    )


def procesar_siguiente_pendiente() -> ProcesoDTO | None:
    p = servicio_ejecutar_procesos().procesar_siguiente()
    if p is None:
        return None
    estado = obtener_estado()
    return _a_dto(p, estado.procesos.listar_etapas(p.id), estado.procesos.posicion_en_cola(p.id))


def recuperar_procesos_abandonados(minutos_inactivo: int = 20) -> int:
    return servicio_ejecutar_procesos().recuperar_abandonados(
        minutos_inactivo=minutos_inactivo
    )


def hay_proceso_gpu_activo() -> bool:
    return obtener_estado().procesos.hay_gpu_activa()


def activo_en_proceso_activo(activo_id: str) -> bool:
    return obtener_estado().procesos.activo_esta_en_uso(activo_id)


def resumen_cola() -> ResumenColaDTO:
    e = obtener_estado()
    return ResumenColaDTO(
        pendientes=e.procesos.contar_pendientes(),
        gpu_ocupada=e.procesos.hay_gpu_activa(),
        tipos_registrados=[t.value for t in e.registro.tipos_registrados()],
        ia_local_disponible=servicio_ejecutar_procesos().ia_local_disponible(),
    )


def listar_todos_procesos(
    *, estado_filtro: JobStatus | None = None, offset: int = 0, limite: int = 50
) -> tuple[list[ProcesoDTO], int]:
    e = obtener_estado()
    procesos, total = e.procesos.listar_todos(
        estado=estado_filtro, offset=offset, limite=limite
    )
    dtos = [
        _a_dto(p, e.procesos.listar_etapas(p.id), e.procesos.posicion_en_cola(p.id))
        for p in procesos
    ]
    return dtos, total


def contar_activos_usuario(usuario_id: str) -> int:
    return obtener_estado().procesos.contar_activos_usuario(usuario_id)


def contar_completados_usuario(usuario_id: str) -> int:
    return obtener_estado().procesos.contar_completados_usuario(usuario_id)


def contar_activos_por_proyectos(proyecto_ids: list[str]) -> dict[str, int]:
    return obtener_estado().procesos.contar_activos_por_proyectos(proyecto_ids)


def listar_recientes_usuario(usuario_id: str, limite: int = 10) -> list[ProcesoDTO]:
    e = obtener_estado()
    procesos = e.procesos.listar_recientes_usuario(usuario_id, limite)
    return [_a_dto(p, [], e.procesos.posicion_en_cola(p.id)) for p in procesos]


def eliminar_procesos_de_proyecto(proyecto_id: str) -> int:
    return obtener_estado().procesos.eliminar_de_proyecto(proyecto_id)
