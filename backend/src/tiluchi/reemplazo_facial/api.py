"""Fachada pública de reemplazo_facial (Regla 4: solo funciones y DTO simples)."""

from __future__ import annotations

from tiluchi.reemplazo_facial.contenedor import construir_flujos, obtener_estado


def obtener_flujos_registrables() -> list[object]:
    return construir_flujos()


def purgar_consentimientos_de_usuario(usuario_id: str) -> int:
    """Usado por config/contenedor.py al eliminar una cuenta (RF-10)."""
    return obtener_estado().consentimientos.eliminar_de_usuario(usuario_id)
