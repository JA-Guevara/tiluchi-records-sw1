"""Entidades puras del dominio cuentas_acceso."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from tiluchi.shared.domain.enums import UserRole


@dataclass
class Usuario:
    id: str
    correo: str
    hash_contrasena: str
    nombre: str | None
    telefono: str | None
    rol: UserRole
    activo: bool
    creado_en: datetime
    actualizado_en: datetime


@dataclass
class SesionRefresh:
    id: str
    usuario_id: str
    token_hash: str
    familia_id: str
    expira_en: datetime
    revocado_en: datetime | None
    creado_en: datetime
    user_agent: str | None = None
    ip: str | None = None

    def esta_vigente(self, ahora: datetime) -> bool:
        return self.revocado_en is None and self.expira_en > ahora


@dataclass
class TokenRestablecimiento:
    id: str
    usuario_id: str
    token_hash: str
    expira_en: datetime
    usado_en: datetime | None
    creado_en: datetime

    def es_valido(self, ahora: datetime) -> bool:
        return self.usado_en is None and self.expira_en > ahora
