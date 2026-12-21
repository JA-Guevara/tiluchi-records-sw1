"""Canal Web Push estándar (VAPID) para navegadores, con pywebpush. No usa Firebase."""

from __future__ import annotations

import json
import logging

from tiluchi.notificaciones.domain.entidades import (
    CanalPush,
    Dispositivo,
    MensajePush,
    ResultadoEnvio,
)

logger = logging.getLogger(__name__)

SEGUNDOS_VIGENCIA = 24 * 3600


class CanalWebPush:
    canal = CanalPush.WEB_PUSH

    def __init__(self, clave_privada: str, clave_publica: str, contacto: str, timeout: float = 10.0) -> None:
        self._clave_privada = clave_privada.strip()
        self._clave_publica = clave_publica.strip()
        self._contacto = contacto
        self._timeout = timeout
        self._vapid = None

    def habilitado(self) -> bool:
        return bool(self._clave_privada and self._clave_publica)

    def _firmador(self):  # noqa: ANN202 - tipo de py_vapid
        if self._vapid is None:
            from py_vapid import Vapid

            self._vapid = Vapid.from_string(private_key=self._clave_privada)
        return self._vapid

    def enviar(self, dispositivo: Dispositivo, mensaje: MensajePush) -> ResultadoEnvio:
        from pywebpush import WebPushException, webpush

        cuerpo = json.dumps(
            {
                "titulo": mensaje.titulo,
                "cuerpo": mensaje.cuerpo,
                "enlace": mensaje.enlace or "/",
                "tipo": mensaje.tipo.value,
                "aviso_id": mensaje.aviso_id,
            },
            ensure_ascii=False,
        )
        try:
            webpush(
                subscription_info={
                    "endpoint": dispositivo.destino,
                    "keys": {"p256dh": dispositivo.p256dh or "", "auth": dispositivo.auth or ""},
                },
                data=cuerpo,
                vapid_private_key=self._firmador(),
                vapid_claims={"sub": self._contacto},
                ttl=SEGUNDOS_VIGENCIA,
                headers={"Urgency": "high" if mensaje.urgente else "normal"},
                timeout=self._timeout,
            )
            return ResultadoEnvio(ok=True)
        except WebPushException as exc:
            estado = exc.response.status_code if exc.response is not None else None
            if estado in (404, 410):
                return ResultadoEnvio(ok=False, dispositivo_invalido=True, error=f"Suscripción vencida ({estado}).")
            reintentable = estado is None or estado == 429 or estado >= 500
            return ResultadoEnvio(
                ok=False, reintentable=reintentable, error=f"Web Push respondió {estado}: {exc}"
            )
        except Exception as exc:  # noqa: BLE001 - red caída, DNS, etc.
            return ResultadoEnvio(ok=False, reintentable=True, error=f"Web Push sin conexión: {exc}")
