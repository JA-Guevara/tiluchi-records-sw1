"""Objetos de valor y políticas puras de cuentas_acceso."""

from __future__ import annotations

import re
from dataclasses import dataclass

from tiluchi.shared.domain.errores import ValidationError

_CORREO_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_TELEFONO_RE = re.compile(r"^[0-9+()\-\s]{0,30}$")


@dataclass(frozen=True)
class Correo:
    valor: str

    def __post_init__(self) -> None:
        normalizado = self.valor.strip().lower()
        if not normalizado or len(normalizado) > 254 or not _CORREO_RE.match(normalizado):
            raise ValidationError("Correo electrónico inválido.", code="INVALID_EMAIL")
        object.__setattr__(self, "valor", normalizado)


@dataclass(frozen=True)
class PoliticaContrasena:
    longitud_minima: int = 8

    def validar(self, contrasena: str) -> None:
        if len(contrasena) < self.longitud_minima:
            raise ValidationError(
                f"La contraseña debe tener al menos {self.longitud_minima} caracteres.",
                code="WEAK_PASSWORD",
            )
        if not any(c.isalpha() for c in contrasena) or not any(c.isdigit() for c in contrasena):
            raise ValidationError(
                "La contraseña debe incluir letras y números.",
                code="WEAK_PASSWORD",
            )


def validar_telefono(telefono: str | None) -> str | None:
    if telefono is None:
        return None
    limpio = telefono.strip()
    if not limpio:
        return None
    if not _TELEFONO_RE.match(limpio):
        raise ValidationError("El teléfono contiene caracteres no válidos.", code="INVALID_PHONE")
    return limpio
