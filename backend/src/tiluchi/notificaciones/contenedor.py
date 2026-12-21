"""Contenedor local del módulo notificaciones.

Cada canal se enciende solo si su configuración está completa en el .env; si no, queda un
CanalApagado y la bandeja de avisos sigue funcionando (degradación segura, como la IA).
"""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session, sessionmaker

from tiluchi.notificaciones.domain.entidades import CanalPush
from tiluchi.notificaciones.domain.puertos import (
    CanalPushPort,
    RepositorioAvisosPort,
    RepositorioDispositivosPort,
    RepositorioEntregasPort,
)
from tiluchi.notificaciones.features.bandeja_avisos.service import ServicioBandejaAvisos
from tiluchi.notificaciones.features.despachar_entregas.service import ServicioDespacharEntregas
from tiluchi.notificaciones.features.dispositivos_push.service import ServicioDispositivosPush
from tiluchi.notificaciones.features.preferencias_avisos.service import (
    ServicioPreferenciasAvisos,
)
from tiluchi.notificaciones.features.registrar_avisos.service import ServicioRegistrarAvisos
from tiluchi.notificaciones.infrastructure.canal_fcm import CanalFCM
from tiluchi.notificaciones.infrastructure.canal_nulo import CanalApagado
from tiluchi.notificaciones.infrastructure.canal_web_push import CanalWebPush
from tiluchi.notificaciones.infrastructure.repositorios import (
    RepositorioAvisosSql,
    RepositorioDispositivosSql,
    RepositorioEntregasSql,
)
from tiluchi.shared.domain.puertos import RelojPort


@dataclass
class EstadoNotificaciones:
    avisos: RepositorioAvisosPort
    dispositivos: RepositorioDispositivosPort
    entregas: RepositorioEntregasPort
    canales: dict[CanalPush, CanalPushPort]
    clave_publica_vapid: str
    reloj: RelojPort


_estado: EstadoNotificaciones | None = None


def crear_canales(
    *,
    push_habilitado: bool,
    vapid_publica: str,
    vapid_privada: str,
    vapid_contacto: str,
    fcm_credenciales: str,
) -> dict[CanalPush, CanalPushPort]:
    if not push_habilitado:
        return {
            CanalPush.WEB_PUSH: CanalApagado(CanalPush.WEB_PUSH, "PUSH_HABILITADO=false"),
            CanalPush.FCM: CanalApagado(CanalPush.FCM, "PUSH_HABILITADO=false"),
        }
    web: CanalPushPort = (
        CanalWebPush(vapid_privada, vapid_publica, vapid_contacto)
        if vapid_publica.strip() and vapid_privada.strip()
        else CanalApagado(CanalPush.WEB_PUSH, "Faltan VAPID_PUBLIC_KEY / VAPID_PRIVATE_KEY.")
    )
    fcm: CanalPushPort = (
        CanalFCM(fcm_credenciales)
        if fcm_credenciales.strip()
        else CanalApagado(CanalPush.FCM, "Falta FCM_CREDENCIALES_JSON.")
    )
    return {CanalPush.WEB_PUSH: web, CanalPush.FCM: fcm}


def configurar(
    *,
    fabrica_sesiones: sessionmaker[Session],
    reloj: RelojPort,
    push_habilitado: bool = True,
    vapid_publica: str = "",
    vapid_privada: str = "",
    vapid_contacto: str = "",
    fcm_credenciales: str = "",
    canales: dict[CanalPush, CanalPushPort] | None = None,
) -> EstadoNotificaciones:
    global _estado
    _estado = EstadoNotificaciones(
        avisos=RepositorioAvisosSql(fabrica_sesiones),
        dispositivos=RepositorioDispositivosSql(fabrica_sesiones),
        entregas=RepositorioEntregasSql(fabrica_sesiones),
        canales=canales
        or crear_canales(
            push_habilitado=push_habilitado,
            vapid_publica=vapid_publica,
            vapid_privada=vapid_privada,
            vapid_contacto=vapid_contacto,
            fcm_credenciales=fcm_credenciales,
        ),
        clave_publica_vapid=vapid_publica.strip(),
        reloj=reloj,
    )
    return _estado


def obtener_estado() -> EstadoNotificaciones:
    if _estado is None:
        raise RuntimeError("El módulo notificaciones no ha sido configurado.")
    return _estado


def servicio_registrar_avisos() -> ServicioRegistrarAvisos:
    e = obtener_estado()
    return ServicioRegistrarAvisos(e.avisos, e.dispositivos, e.canales, e.reloj)


def servicio_despachar_entregas() -> ServicioDespacharEntregas:
    e = obtener_estado()
    return ServicioDespacharEntregas(e.entregas, e.dispositivos, e.canales, e.reloj)


def servicio_bandeja_avisos() -> ServicioBandejaAvisos:
    e = obtener_estado()
    return ServicioBandejaAvisos(e.avisos, e.reloj)


def servicio_dispositivos_push() -> ServicioDispositivosPush:
    e = obtener_estado()
    return ServicioDispositivosPush(e.dispositivos, e.avisos, e.canales, e.clave_publica_vapid, e.reloj)


def servicio_preferencias_avisos() -> ServicioPreferenciasAvisos:
    return ServicioPreferenciasAvisos(obtener_estado().avisos)
