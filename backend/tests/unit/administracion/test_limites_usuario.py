"""Pruebas unitarias puras de administracion (validación de límites por usuario)."""

from __future__ import annotations

import pytest

from tiluchi.administracion.domain.entidades import LimitesUsuario
from tiluchi.shared.domain.errores import ValidationError


def test_limites_usuario_rangos_validos_e_invalidos() -> None:
    lim = LimitesUsuario(
        usuario_id="u1",
        max_tamano_mb=100,
        max_duracion_segundos=600,
        max_procesos_simultaneos=4,
    )
    assert lim.max_tamano_mb == 100

    with pytest.raises(ValidationError):
        LimitesUsuario(usuario_id="u1", max_tamano_mb=0)
    with pytest.raises(ValidationError):
        LimitesUsuario(usuario_id="u1", max_duracion_segundos=5)
    with pytest.raises(ValidationError):
        LimitesUsuario(usuario_id="u1", max_procesos_simultaneos=25)
