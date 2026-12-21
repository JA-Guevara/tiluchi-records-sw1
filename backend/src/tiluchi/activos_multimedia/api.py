"""Fachada pública de activos_multimedia (Regla 4: solo funciones y DTO simples)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from tiluchi.activos_multimedia.contenedor import (
    obtener_estado,
    servicio_limpiar_temporales,
)
from tiluchi.activos_multimedia.domain.entidades import ActivoMultimedia
from tiluchi.activos_multimedia.domain.reglas import sanitizar_nombre_archivo
from tiluchi.shared.domain.enums import (
    MediaAssetKind,
    MediaAssetOrigin,
    MediaAssetStatus,
)
from tiluchi.shared.domain.errores import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationError,
)
from tiluchi.shared.domain.tipos import nuevo_id


@dataclass(frozen=True)
class ActivoDTO:
    id: str
    proyecto_id: str
    usuario_id: str
    tipo: MediaAssetKind
    origen: MediaAssetOrigin
    estado: MediaAssetStatus
    nombre_archivo: str
    tipo_mime: str
    clave_objeto: str
    tamano_bytes: int | None
    duracion_segundos: float | None
    metadatos: dict[str, Any]
    creado_en: datetime


def _a_dto(a: ActivoMultimedia) -> ActivoDTO:
    return ActivoDTO(
        id=a.id,
        proyecto_id=a.proyecto_id,
        usuario_id=a.usuario_id,
        tipo=a.tipo,
        origen=a.origen,
        estado=a.estado,
        nombre_archivo=a.nombre_archivo,
        tipo_mime=a.tipo_mime,
        clave_objeto=a.clave_objeto,
        tamano_bytes=a.tamano_bytes,
        duracion_segundos=a.duracion_segundos,
        metadatos=dict(a.metadatos),
        creado_en=a.creado_en,
    )


def obtener_activo(activo_id: str) -> ActivoDTO | None:
    activo = obtener_estado().activos.buscar_por_id(activo_id)
    return _a_dto(activo) if activo else None


def obtener_activo_listo(
    activo_id: str,
    *,
    proyecto_id: str,
    usuario_id: str | None = None,
    tipos_permitidos: set[MediaAssetKind] | None = None,
) -> ActivoDTO:
    activo = obtener_estado().activos.buscar_por_id(activo_id)
    if activo is None:
        raise NotFoundError("Activo multimedia no encontrado.", code="ASSET_NOT_FOUND")
    if activo.proyecto_id != proyecto_id:
        raise ValidationError(
            "El activo multimedia no pertenece al proyecto indicado.",
            code="ASSET_PROJECT_MISMATCH",
        )
    if usuario_id is not None and activo.usuario_id != usuario_id:
        raise ForbiddenError("No tienes permiso sobre este activo.", code="ASSET_FORBIDDEN")
    if activo.estado != MediaAssetStatus.READY:
        raise ConflictError("El archivo aún no está listo para procesarse.", code="ASSET_NOT_READY")
    if tipos_permitidos is not None and activo.tipo not in tipos_permitidos:
        permitidos = ", ".join(sorted(t.value for t in tipos_permitidos))
        raise ValidationError(
            f"El activo es de tipo {activo.tipo.value}; se esperaba: {permitidos}.",
            code="INVALID_ASSET_KIND",
        )
    return _a_dto(activo)


def leer_bytes_activo(activo_id: str) -> tuple[ActivoDTO, bytes]:
    estado = obtener_estado()
    activo = estado.activos.buscar_por_id(activo_id)
    if activo is None:
        raise NotFoundError("Activo multimedia no encontrado.", code="ASSET_NOT_FOUND")
    datos = estado.almacenamiento.leer_bytes(activo.clave_objeto)
    return _a_dto(activo), datos


def crear_activo_generado(
    *,
    proyecto_id: str,
    usuario_id: str,
    tipo: MediaAssetKind,
    nombre_archivo: str,
    tipo_mime: str,
    contenido: bytes,
    duracion_segundos: float | None = None,
    metadatos: dict[str, Any] | None = None,
) -> ActivoDTO:
    estado = obtener_estado()
    activo_id = nuevo_id()
    nombre_limpio = sanitizar_nombre_archivo(nombre_archivo)
    clave = f"proyectos/{proyecto_id}/generados/{activo_id}_{nombre_limpio}"
    tamano = estado.almacenamiento.guardar_bytes(clave, contenido, tipo_mime)
    ahora = estado.reloj.ahora()
    guardado = estado.activos.guardar(
        ActivoMultimedia(
            id=activo_id,
            proyecto_id=proyecto_id,
            usuario_id=usuario_id,
            tipo=tipo,
            origen=MediaAssetOrigin.GENERATED,
            estado=MediaAssetStatus.READY,
            nombre_archivo=nombre_limpio,
            tipo_mime=tipo_mime,
            clave_objeto=clave,
            tamano_bytes=tamano,
            duracion_segundos=duracion_segundos,
            metadatos=dict(metadatos or {}),
            creado_en=ahora,
            actualizado_en=ahora,
        )
    )
    return _a_dto(guardado)


def listar_activos_proyecto(
    proyecto_id: str,
    *,
    origen: MediaAssetOrigin | None = None,
    tipo: MediaAssetKind | None = None,
) -> list[ActivoDTO]:
    items = obtener_estado().activos.listar_por_proyecto(
        proyecto_id, origen=origen, tipo=tipo
    )
    return [_a_dto(a) for a in items]


def duplicar_referencias_proyecto(
    proyecto_origen_id: str, proyecto_destino_id: str, usuario_id: str
) -> dict[str, str]:
    estado = obtener_estado()
    originales = estado.activos.listar_por_proyecto(proyecto_origen_id)
    mapa: dict[str, str] = {}
    ahora = estado.reloj.ahora()
    for orig in originales:
        if orig.estado != MediaAssetStatus.READY:
            continue
        copia_id = nuevo_id()
        estado.activos.guardar(
            ActivoMultimedia(
                id=copia_id,
                proyecto_id=proyecto_destino_id,
                usuario_id=usuario_id,
                tipo=orig.tipo,
                origen=orig.origen,
                estado=orig.estado,
                nombre_archivo=orig.nombre_archivo,
                tipo_mime=orig.tipo_mime,
                clave_objeto=orig.clave_objeto,
                tamano_bytes=orig.tamano_bytes,
                duracion_segundos=orig.duracion_segundos,
                metadatos={**orig.metadatos, "referenciado_desde": orig.id},
                creado_en=ahora,
                actualizado_en=ahora,
            )
        )
        mapa[orig.id] = copia_id
    return mapa


def eliminar_activos_por_ids(activo_ids: list[str]) -> int:
    estado = obtener_estado()
    eliminados = 0
    for activo_id in set(activo_ids):
        activo = estado.activos.buscar_por_id(activo_id)
        if activo is None:
            continue
        referencias = estado.activos.contar_referencias_clave(activo.clave_objeto)
        estado.activos.eliminar(activo.id)
        if referencias <= 1:
            estado.almacenamiento.eliminar_objeto(activo.clave_objeto)
        eliminados += 1
    return eliminados


def eliminar_activos_de_proyecto(proyecto_id: str) -> int:
    estado = obtener_estado()
    activos = estado.activos.listar_por_proyecto(proyecto_id)
    return eliminar_activos_por_ids([a.id for a in activos])


def contar_activos_por_proyectos(proyecto_ids: list[str]) -> dict[str, int]:
    return obtener_estado().activos.contar_por_proyectos(proyecto_ids)


def listar_recientes_generados(usuario_id: str, limite: int = 10) -> list[ActivoDTO]:
    return [_a_dto(a) for a in obtener_estado().activos.listar_recientes_generados(usuario_id, limite)]


def proyectos_con_tipo_activo(usuario_id: str, tipo_str: str) -> set[str]:
    try:
        tipo = MediaAssetKind(tipo_str)
    except ValueError:
        return set()
    return obtener_estado().activos.proyectos_con_tipo(usuario_id, tipo)


def limpiar_huerfanos_expirados(antiguedad_minutos: int = 60) -> int:
    return servicio_limpiar_temporales().limpiar_huerfanos(
        antiguedad_minutos=antiguedad_minutos
    )
