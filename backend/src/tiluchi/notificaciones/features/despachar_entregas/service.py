"""Envía las entregas push pendientes. Solo lo ejecuta el worker (sin router)."""

from __future__ import annotations

import logging

from tiluchi.notificaciones.domain.entidades import CanalPush, ResultadoEnvio
from tiluchi.notificaciones.domain.puertos import (
    CanalPushPort,
    RepositorioDispositivosPort,
    RepositorioEntregasPort,
)
from tiluchi.notificaciones.domain.reglas import recortar_error, siguiente_intento
from tiluchi.shared.domain.puertos import RelojPort

logger = logging.getLogger(__name__)


class ServicioDespacharEntregas:
    def __init__(
        self,
        entregas: RepositorioEntregasPort,
        dispositivos: RepositorioDispositivosPort,
        canales: dict[CanalPush, CanalPushPort],
        reloj: RelojPort,
    ) -> None:
        self._entregas = entregas
        self._dispositivos = dispositivos
        self._canales = canales
        self._reloj = reloj

    def despachar(self, limite: int = 50) -> int:
        """Devuelve cuántas entregas se enviaron con éxito en esta vuelta."""
        ahora = self._reloj.ahora()
        enviadas = 0
        for pendiente in self._entregas.pendientes(ahora, limite):
            entrega, dispositivo = pendiente.entrega, pendiente.dispositivo
            intentos = entrega.intentos + 1
            canal = self._canales.get(dispositivo.canal)
            if canal is None or not canal.habilitado():
                self._entregas.marcar_fallida(entrega.id, intentos, "El canal está apagado.")
                continue
            try:
                resultado = canal.enviar(dispositivo, pendiente.mensaje)
            except Exception as exc:  # noqa: BLE001 - un canal nunca debe detener el despacho
                resultado = ResultadoEnvio(ok=False, reintentable=True, error=str(exc))

            error = recortar_error(resultado.error)
            if resultado.ok:
                self._entregas.marcar_enviada(entrega.id, ahora)
                enviadas += 1
            elif resultado.dispositivo_invalido:
                logger.info("Dispositivo %s ya no existe en %s; se desactiva.", dispositivo.id, dispositivo.canal)
                self._entregas.marcar_fallida(entrega.id, intentos, error)
                self._dispositivos.desactivar(dispositivo.id)
            else:
                proximo = siguiente_intento(intentos, ahora) if resultado.reintentable else None
                if proximo is None:
                    logger.warning("Entrega %s falló sin más reintentos: %s", entrega.id, error)
                    self._entregas.marcar_fallida(entrega.id, intentos, error)
                else:
                    self._entregas.programar_reintento(entrega.id, intentos, proximo, error)
        return enviadas
