"""Canal Firebase Cloud Messaging (API HTTP v1) para la app Android.

Usa la cuenta de servicio cuyo archivo JSON indica FCM_CREDENCIALES_JSON. El archivo vive fuera
del repositorio; aquí solo se lee su ruta. Se usa google-auth + httpx en lugar de firebase-admin
para no instalar Firestore, Storage ni gRPC, que este proyecto no necesita.
"""

from __future__ import annotations

import json
import logging
import threading
from pathlib import Path
from typing import Any

import httpx

from tiluchi.notificaciones.domain.entidades import (
    CanalPush,
    Dispositivo,
    MensajePush,
    ResultadoEnvio,
)

logger = logging.getLogger(__name__)

ALCANCE_FCM = "https://www.googleapis.com/auth/firebase.messaging"
CANAL_ANDROID = "procesos"  # mismo canal que crea la app (AvisosLocales)


class CanalFCM:
    canal = CanalPush.FCM

    def __init__(self, ruta_credenciales: str, timeout: float = 10.0) -> None:
        self._ruta = Path(ruta_credenciales).expanduser() if ruta_credenciales.strip() else None
        self._timeout = timeout
        self._credenciales: Any = None
        self._proyecto: str | None = None
        self._candado = threading.Lock()
        self._error_carga: str | None = None

    def _cargar(self) -> bool:
        if self._credenciales is not None:
            return True
        if self._error_carga is not None or self._ruta is None:
            return False
        try:
            from google.oauth2 import service_account

            datos = json.loads(self._ruta.read_text(encoding="utf-8"))
            self._proyecto = datos["project_id"]
            self._credenciales = service_account.Credentials.from_service_account_info(
                datos, scopes=[ALCANCE_FCM]
            )
            return True
        except FileNotFoundError:
            self._error_carga = "No existe el archivo indicado en FCM_CREDENCIALES_JSON."
        except Exception as exc:  # noqa: BLE001 - JSON roto o sin campos
            self._error_carga = f"No se pudo leer la cuenta de servicio de Firebase: {type(exc).__name__}"
        logger.warning("FCM apagado: %s", self._error_carga)
        return False

    def habilitado(self) -> bool:
        return self._cargar()

    @property
    def proyecto(self) -> str | None:
        return self._proyecto if self._cargar() else None

    def _token_acceso(self) -> str:
        from google.auth.transport.requests import Request

        with self._candado:
            if not self._credenciales.valid:
                self._credenciales.refresh(Request())
            return str(self._credenciales.token)

    def construir_mensaje(self, token: str, mensaje: MensajePush) -> dict[str, Any]:
        return {
            "message": {
                "token": token,
                "notification": {"title": mensaje.titulo, "body": mensaje.cuerpo},
                "data": {
                    "aviso_id": mensaje.aviso_id,
                    "tipo": mensaje.tipo.value,
                    "enlace": mensaje.enlace or "/",
                    **({"proceso_id": mensaje.proceso_id} if mensaje.proceso_id else {}),
                },
                "android": {
                    "priority": "HIGH" if mensaje.urgente else "NORMAL",
                    "notification": {"channel_id": CANAL_ANDROID},
                },
            }
        }

    def enviar(
        self, dispositivo: Dispositivo, mensaje: MensajePush, *, solo_validar: bool = False
    ) -> ResultadoEnvio:
        if not self._cargar():
            return ResultadoEnvio(ok=False, error=self._error_carga)
        cuerpo = self.construir_mensaje(dispositivo.destino, mensaje)
        if solo_validar:
            cuerpo["validate_only"] = True
        url = f"https://fcm.googleapis.com/v1/projects/{self._proyecto}/messages:send"
        try:
            respuesta = httpx.post(
                url,
                json=cuerpo,
                headers={"Authorization": f"Bearer {self._token_acceso()}"},
                timeout=self._timeout,
            )
        except Exception as exc:  # noqa: BLE001 - red caída o error al renovar el token
            return ResultadoEnvio(ok=False, reintentable=True, error=f"FCM sin conexión: {type(exc).__name__}")
        return interpretar_respuesta_fcm(respuesta.status_code, respuesta.text)


def interpretar_respuesta_fcm(estado: int, texto: str) -> ResultadoEnvio:
    if 200 <= estado < 300:
        return ResultadoEnvio(ok=True)
    try:
        error = json.loads(texto).get("error", {})
    except ValueError:
        error = {}
    mensaje = str(error.get("message") or texto)[:200]
    codigos = {
        d.get("errorCode")
        for d in error.get("details", [])
        if isinstance(d, dict) and d.get("errorCode")
    }
    if "UNREGISTERED" in codigos or "SENDER_ID_MISMATCH" in codigos or estado == 404:
        return ResultadoEnvio(ok=False, dispositivo_invalido=True, error=f"Token FCM inválido: {mensaje}")
    if estado == 400 and "registration token" in mensaje.lower():
        return ResultadoEnvio(ok=False, dispositivo_invalido=True, error=f"Token FCM inválido: {mensaje}")
    reintentable = estado in (401, 429) or estado >= 500
    return ResultadoEnvio(ok=False, reintentable=reintentable, error=f"FCM respondió {estado}: {mensaje}")
