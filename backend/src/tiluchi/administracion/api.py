"""Fachada pública de administracion (Regla 4: solo funciones y DTO simples)."""

from __future__ import annotations

from dataclasses import dataclass

from tiluchi.administracion.contenedor import (
    servicio_consultar_auditoria,
    servicio_gestionar_limites,
)
from tiluchi.shared.domain.eventos import EventoDominio


@dataclass(frozen=True)
class LimitesUsuarioDTO:
    usuario_id: str
    max_tamano_mb: int
    max_duracion_segundos: int
    max_procesos_simultaneos: int


def obtener_limites_efectivos(usuario_id: str) -> LimitesUsuarioDTO:
    lim = servicio_gestionar_limites().obtener(usuario_id)
    return LimitesUsuarioDTO(
        usuario_id=lim.usuario_id,
        max_tamano_mb=lim.max_tamano_mb,
        max_duracion_segundos=lim.max_duracion_segundos,
        max_procesos_simultaneos=lim.max_procesos_simultaneos,
    )


def registrar_evento_auditoria(evento: EventoDominio) -> None:
    servicio_consultar_auditoria().registrar_desde_evento(evento)
