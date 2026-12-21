"""Fachada pública de proyectos_estudio (Regla 4: solo funciones y DTO simples)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from tiluchi.proyectos_estudio.contenedor import obtener_estado
from tiluchi.shared.domain.errores import ForbiddenError, NotFoundError


@dataclass(frozen=True)
class ProyectoDTO:
    id: str
    usuario_id: str
    titulo: str
    descripcion: str | None
    portada_activo_id: str | None
    creado_en: datetime
    actualizado_en: datetime


def _a_dto(p: object) -> ProyectoDTO:
    return ProyectoDTO(
        id=getattr(p, "id"),
        usuario_id=getattr(p, "usuario_id"),
        titulo=getattr(p, "titulo"),
        descripcion=getattr(p, "descripcion"),
        portada_activo_id=getattr(p, "portada_activo_id"),
        creado_en=getattr(p, "creado_en"),
        actualizado_en=getattr(p, "actualizado_en"),
    )


def verificar_propiedad(proyecto_id: str, usuario_id: str) -> ProyectoDTO:
    estado = obtener_estado()
    proyecto = estado.proyectos.buscar_por_id(proyecto_id)
    if proyecto is None:
        raise NotFoundError("Proyecto no encontrado.", code="PROJECT_NOT_FOUND")
    if proyecto.usuario_id != usuario_id:
        raise ForbiddenError("No tienes permiso sobre este proyecto.", code="PROJECT_FORBIDDEN")
    return _a_dto(proyecto)


def obtener_proyecto(proyecto_id: str) -> ProyectoDTO | None:
    estado = obtener_estado()
    proyecto = estado.proyectos.buscar_por_id(proyecto_id)
    return _a_dto(proyecto) if proyecto else None


def listar_ids_proyectos_usuario(usuario_id: str) -> list[str]:
    return obtener_estado().proyectos.listar_ids_de_usuario(usuario_id)


def actualizar_portada(proyecto_id: str, usuario_id: str, activo_id: str | None) -> ProyectoDTO:
    estado = obtener_estado()
    proyecto = estado.proyectos.buscar_por_id(proyecto_id)
    if proyecto is None:
        raise NotFoundError("Proyecto no encontrado.", code="PROJECT_NOT_FOUND")
    if proyecto.usuario_id != usuario_id:
        raise ForbiddenError("No tienes permiso sobre este proyecto.", code="PROJECT_FORBIDDEN")
    proyecto.portada_activo_id = activo_id
    proyecto.actualizado_en = estado.reloj.ahora()
    return _a_dto(estado.proyectos.guardar(proyecto))


def eliminar_proyectos_de_usuario(usuario_id: str) -> list[str]:
    estado = obtener_estado()
    ids = estado.proyectos.listar_ids_de_usuario(usuario_id)
    for proyecto_id in ids:
        estado.proyectos.eliminar(proyecto_id)
    return ids
