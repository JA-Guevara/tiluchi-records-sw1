"""Canal apagado: se usa cuando faltan sus claves en el .env (degradación segura)."""

from __future__ import annotations

from tiluchi.notificaciones.domain.entidades import (
    CanalPush,
    Dispositivo,
    MensajePush,
    ResultadoEnvio,
)


class CanalApagado:
    def __init__(self, canal: CanalPush, motivo: str) -> None:
        self.canal = canal
        self.motivo = motivo

    def habilitado(self) -> bool:
        return False

    def enviar(self, dispositivo: Dispositivo, mensaje: MensajePush) -> ResultadoEnvio:
        return ResultadoEnvio(ok=False, error=self.motivo)
