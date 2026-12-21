"""Proveedor de tokens JWT de acceso corto (15 min) y tokens opacos de refresco."""

from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt

from tiluchi.shared.domain.errores import UnauthorizedError


class ProveedorTokensJwt:
    def __init__(self, secreto: str, minutos_acceso: int = 15, algoritmo: str = "HS256") -> None:
        self._secreto = secreto
        self._minutos_acceso = minutos_acceso
        self._algoritmo = algoritmo

    def emitir_acceso(self, usuario_id: str, correo: str, rol: str) -> str:
        ahora = datetime.now(timezone.utc)
        carga = {
            "sub": usuario_id,
            "email": correo,
            "role": rol,
            "iat": int(ahora.timestamp()),
            "exp": int((ahora + timedelta(minutes=self._minutos_acceso)).timestamp()),
        }
        return jwt.encode(carga, self._secreto, algorithm=self._algoritmo)

    def decodificar_acceso(self, token: str) -> dict[str, Any]:
        try:
            return jwt.decode(token, self._secreto, algorithms=[self._algoritmo])
        except jwt.ExpiredSignatureError as exc:
            raise UnauthorizedError("El token de sesión ha expirado.", code="TOKEN_EXPIRED") from exc
        except jwt.InvalidTokenError as exc:
            raise UnauthorizedError("Token de sesión inválido.", code="TOKEN_INVALID") from exc

    def generar_token_opaco(self) -> str:
        return secrets.token_urlsafe(32)

    def hash_token(self, token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()
