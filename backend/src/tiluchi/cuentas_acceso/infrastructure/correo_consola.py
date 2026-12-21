"""Adaptador de envío de correo de recuperación (consola en desarrollo, nunca en JSON HTTP)."""

from __future__ import annotations

import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class EnviadorCorreoConsola:
    """En desarrollo escribe aviso controlado; en producción se sustituye por SMTP/SES (LSP)."""

    def __init__(self, entorno: str = "development") -> None:
        self._entorno = entorno
        self.ultimo_envio: dict[str, str] | None = None

    def enviar_recuperacion(self, destinatario: str, token_plano: str, expira_en: datetime) -> None:
        self.ultimo_envio = {
            "destinatario": destinatario,
            "token": token_plano,
            "expira_en": expira_en.isoformat(),
        }
        if self._entorno == "development":
            logger.info(
                "[CORREO DEV] Recuperación solicitada para %s (expira %s)",
                destinatario,
                expira_en.isoformat(),
            )
