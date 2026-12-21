"""NRF-02, NRF-05, NRF-08: registrar los dispositivos que reciben push y enviar un aviso de prueba."""

from __future__ import annotations

from dataclasses import dataclass

from tiluchi.notificaciones.domain.entidades import CanalPush, Dispositivo
from tiluchi.notificaciones.domain.puertos import (
    CanalPushPort,
    RepositorioAvisosPort,
    RepositorioDispositivosPort,
)
from tiluchi.notificaciones.domain.reglas import aviso_de_prueba, planificar_entregas
from tiluchi.shared.domain.errores import NotFoundError, ServiceUnavailableError, ValidationError
from tiluchi.shared.domain.puertos import RelojPort
from tiluchi.shared.domain.tipos import nuevo_id

LARGO_MAXIMO_DESTINO = 2048


@dataclass(frozen=True)
class ConfiguracionPush:
    canales_activos: list[CanalPush]
    clave_publica_web_push: str | None


class ServicioDispositivosPush:
    def __init__(
        self,
        dispositivos: RepositorioDispositivosPort,
        avisos: RepositorioAvisosPort,
        canales: dict[CanalPush, CanalPushPort],
        clave_publica_vapid: str,
        reloj: RelojPort,
    ) -> None:
        self._dispositivos = dispositivos
        self._avisos = avisos
        self._canales = canales
        self._clave_publica = clave_publica_vapid
        self._reloj = reloj

    def _activos(self) -> set[CanalPush]:
        return {c for c, canal in self._canales.items() if canal.habilitado()}

    def configuracion(self) -> ConfiguracionPush:
        activos = self._activos()
        return ConfiguracionPush(
            canales_activos=sorted(activos),
            clave_publica_web_push=self._clave_publica if CanalPush.WEB_PUSH in activos else None,
        )

    def registrar(
        self,
        usuario_id: str,
        canal: CanalPush,
        destino: str,
        *,
        p256dh: str | None = None,
        auth: str | None = None,
        plataforma: str | None = None,
        nombre: str | None = None,
    ) -> Dispositivo:
        destino = destino.strip()
        if not destino or len(destino) > LARGO_MAXIMO_DESTINO:
            raise ValidationError("El destino del dispositivo no es válido.", code="INVALID_PUSH_TARGET")
        if canal == CanalPush.WEB_PUSH:
            if not destino.startswith("https://") or not p256dh or not auth:
                raise ValidationError(
                    "La suscripción del navegador está incompleta.", code="INVALID_PUSH_SUBSCRIPTION"
                )
        if canal not in self._activos():
            raise ServiceUnavailableError(
                "Las notificaciones push de este tipo no están configuradas en el servidor.",
                code="PUSH_CHANNEL_DISABLED",
            )
        ahora = self._reloj.ahora()
        return self._dispositivos.registrar(
            Dispositivo(
                id=nuevo_id(),
                usuario_id=usuario_id,
                canal=canal,
                destino=destino,
                creado_en=ahora,
                p256dh=p256dh,
                auth=auth,
                plataforma=(plataforma or None) and plataforma[:30],
                nombre=(nombre or None) and nombre[:120],
                ultimo_uso_en=ahora,
            )
        )

    def listar(self, usuario_id: str) -> list[Dispositivo]:
        return self._dispositivos.listar(usuario_id)

    def eliminar(self, id: str, usuario_id: str) -> None:
        if not self._dispositivos.eliminar(id, usuario_id):
            raise NotFoundError("Dispositivo no encontrado.", code="PUSH_DEVICE_NOT_FOUND")

    def dar_de_baja(self, destino: str, usuario_id: str) -> bool:
        return self._dispositivos.eliminar_por_destino(destino.strip(), usuario_id)

    def enviar_prueba(self, usuario_id: str) -> int:
        """Guarda un aviso de prueba y devuelve a cuántos dispositivos se enviará."""
        ahora = self._reloj.ahora()
        aviso = aviso_de_prueba(usuario_id, ahora)
        activos = self._activos()
        entregas = planificar_entregas(
            aviso,
            self._avisos.obtener_preferencias(usuario_id),
            self._dispositivos.listar(usuario_id) if activos else [],
            activos,
            ahora,
        )
        self._avisos.guardar_con_entregas(aviso, entregas)
        return len(entregas)
