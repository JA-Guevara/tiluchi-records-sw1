"""Fachada pública de produccion_videoclip (Regla 4: solo funciones y DTO simples)."""

from __future__ import annotations

from tiluchi.produccion_videoclip.contenedor import construir_flujos


def obtener_flujos_registrables() -> list[object]:
    return construir_flujos()
