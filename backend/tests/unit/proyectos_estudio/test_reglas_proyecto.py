"""Pruebas unitarias puras de proyectos_estudio."""

from __future__ import annotations

import pytest

from tiluchi.proyectos_estudio.domain.entidades import (
    MetricasDashboard,
    validar_titulo_proyecto,
)
from tiluchi.shared.domain.errores import ValidationError


def test_validar_titulo_proyecto() -> None:
    assert validar_titulo_proyecto("  Mi Tema Acústico  ") == "Mi Tema Acústico"
    with pytest.raises(ValidationError):
        validar_titulo_proyecto("   ")
    with pytest.raises(ValidationError):
        validar_titulo_proyecto("x" * 151)


def test_metricas_dashboard_valores_por_defecto() -> None:
    m = MetricasDashboard()
    assert m.procesos_activos == 0
    assert m.resultados_recientes == []
    assert m.conteo_por_proyecto == {}
