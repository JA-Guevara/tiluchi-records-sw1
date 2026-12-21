"""Fachada pública de asistente_creativo (Regla 4: solo funciones y DTO simples)."""

from __future__ import annotations

from tiluchi.asistente_creativo.contenedor import obtener_estado


def eliminar_conversaciones_de_proyecto(proyecto_id: str) -> int:
    return obtener_estado().conversaciones.eliminar_de_proyecto(proyecto_id)
