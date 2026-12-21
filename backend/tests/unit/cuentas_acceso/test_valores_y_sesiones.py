"""Pruebas unitarias puras de cuentas_acceso (valores y expiración de sesiones/tokens)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from tiluchi.cuentas_acceso.domain.entidades import SesionRefresh, TokenRestablecimiento
from tiluchi.cuentas_acceso.domain.valores import (
    Correo,
    PoliticaContrasena,
    validar_telefono,
)
from tiluchi.shared.domain.errores import ValidationError


def test_correo_normaliza_y_rechaza_formatos_invalidos() -> None:
    assert Correo("  Usuario@Tiluchi.COM ").valor == "usuario@tiluchi.com"
    for invalido in ("", "sin-arroba", "a@b", "con espacios@dominio.com"):
        with pytest.raises(ValidationError):
            Correo(invalido)


def test_politica_contrasena_y_telefono() -> None:
    politica = PoliticaContrasena()
    politica.validar("Musica2026")
    with pytest.raises(ValidationError):
        politica.validar("corta1")
    with pytest.raises(ValidationError):
        politica.validar("sololetras")
    with pytest.raises(ValidationError):
        politica.validar("12345678")

    assert validar_telefono("  +591 700-12345 ") == "+591 700-12345"
    assert validar_telefono("   ") is None
    with pytest.raises(ValidationError):
        validar_telefono("abc-invalido")


def test_vigencia_de_sesion_y_token_reset() -> None:
    ahora = datetime(2026, 12, 21, 8, 0, tzinfo=timezone.utc)
    sesion = SesionRefresh(
        id="s1",
        usuario_id="u1",
        token_hash="h",
        familia_id="f1",
        expira_en=ahora + timedelta(days=7),
        revocado_en=None,
        creado_en=ahora,
    )
    assert sesion.esta_vigente(ahora) is True
    assert sesion.esta_vigente(ahora + timedelta(days=8)) is False

    token = TokenRestablecimiento(
        id="t1",
        usuario_id="u1",
        token_hash="h",
        expira_en=ahora + timedelta(minutes=30),
        usado_en=None,
        creado_en=ahora,
    )
    assert token.es_valido(ahora + timedelta(minutes=10)) is True
    token.usado_en = ahora + timedelta(minutes=5)
    assert token.es_valido(ahora + timedelta(minutes=10)) is False
