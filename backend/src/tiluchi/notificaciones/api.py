"""Fachada pública de notificaciones (Regla 4: solo funciones y tipos simples)."""

from __future__ import annotations

from tiluchi.notificaciones.contenedor import (
    obtener_estado,
    servicio_despachar_entregas,
    servicio_registrar_avisos,
)
from tiluchi.notificaciones.domain.reglas import EVENTOS_CON_AVISO
from tiluchi.shared.domain.eventos import EventoDominio

__all__ = [
    "EVENTOS_CON_AVISO",
    "despachar_pendientes",
    "eliminar_avisos_de_proyecto",
    "eliminar_datos_de_usuario",
    "estado_canales",
    "registrar_desde_evento",
]


def registrar_desde_evento(evento: EventoDominio) -> str | None:
    """Suscriptor del bus: crea el aviso y sus entregas push. Devuelve el id del aviso."""
    aviso = servicio_registrar_avisos().manejar(evento)
    return aviso.id if aviso else None


def despachar_pendientes(limite: int = 50) -> int:
    """Lo llama el worker: envía las entregas push pendientes."""
    return servicio_despachar_entregas().despachar(limite)


def eliminar_datos_de_usuario(usuario_id: str) -> None:
    obtener_estado().avisos.eliminar_de_usuario(usuario_id)


def eliminar_avisos_de_proyecto(proyecto_id: str) -> None:
    obtener_estado().avisos.eliminar_de_proyecto(proyecto_id)


def estado_canales() -> dict[str, bool]:
    return {c.value: canal.habilitado() for c, canal in obtener_estado().canales.items()}
