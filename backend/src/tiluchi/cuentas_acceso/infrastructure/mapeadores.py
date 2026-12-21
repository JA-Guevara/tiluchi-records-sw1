"""Mapeadores fila ORM <-> entidades puras de cuentas_acceso."""

from __future__ import annotations

from datetime import datetime, timezone

from tiluchi.cuentas_acceso.domain.entidades import (
    SesionRefresh,
    TokenRestablecimiento,
    Usuario,
)
from tiluchi.cuentas_acceso.infrastructure.orm import (
    SesionRefreshORM,
    TokenResetORM,
    UsuarioORM,
)
from tiluchi.shared.domain.enums import UserRole


def _asegurar_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def usuario_desde_orm(fila: UsuarioORM) -> Usuario:
    return Usuario(
        id=fila.id,
        correo=fila.email,
        hash_contrasena=fila.password_hash,
        nombre=fila.name,
        telefono=fila.phone,
        rol=UserRole(fila.role),
        activo=fila.is_active,
        creado_en=_asegurar_utc(fila.created_at) or datetime.now(timezone.utc),
        actualizado_en=_asegurar_utc(fila.updated_at) or datetime.now(timezone.utc),
    )


def sesion_desde_orm(fila: SesionRefreshORM) -> SesionRefresh:
    return SesionRefresh(
        id=fila.id,
        usuario_id=fila.user_id,
        token_hash=fila.token_hash,
        familia_id=fila.family_id,
        expira_en=_asegurar_utc(fila.expires_at) or datetime.now(timezone.utc),
        revocado_en=_asegurar_utc(fila.revoked_at),
        creado_en=_asegurar_utc(fila.created_at) or datetime.now(timezone.utc),
        user_agent=fila.user_agent,
        ip=fila.ip_address,
    )


def reset_desde_orm(fila: TokenResetORM) -> TokenRestablecimiento:
    return TokenRestablecimiento(
        id=fila.id,
        usuario_id=fila.user_id,
        token_hash=fila.token_hash,
        expira_en=_asegurar_utc(fila.expires_at) or datetime.now(timezone.utc),
        usado_en=_asegurar_utc(fila.used_at),
        creado_en=_asegurar_utc(fila.created_at) or datetime.now(timezone.utc),
    )
