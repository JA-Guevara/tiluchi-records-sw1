"""Adaptadores de hash Bcrypt y reloj UTC."""

from datetime import datetime, timezone

import bcrypt

from tiluchi.shared.domain.errores import ValidationError

# bcrypt solo usa los primeros 72 bytes; desde bcrypt 5 rechaza contraseñas más largas.
MAX_BYTES_CONTRASENA = 72


class RelojUtc:
    def ahora(self) -> datetime:
        return datetime.now(timezone.utc)


class HasherBcrypt:
    def __init__(self, rondas: int = 10) -> None:
        self._rondas = rondas

    def encriptar(self, texto_plano: str) -> str:
        datos = texto_plano.encode("utf-8")
        if len(datos) > MAX_BYTES_CONTRASENA:
            raise ValidationError(
                "La contraseña es demasiado larga: usa como máximo 72 caracteres "
                "(menos si lleva tildes o ñ).",
                code="PASSWORD_TOO_LONG",
            )
        sal = bcrypt.gensalt(rounds=self._rondas)
        return bcrypt.hashpw(datos, sal).decode("utf-8")

    def verificar(self, texto_plano: str, hash_almacenado: str) -> bool:
        if len(texto_plano.encode("utf-8")) > MAX_BYTES_CONTRASENA:
            return False
        try:
            return bcrypt.checkpw(
                texto_plano.encode("utf-8"),
                hash_almacenado.encode("utf-8"),
            )
        except ValueError:
            return False
