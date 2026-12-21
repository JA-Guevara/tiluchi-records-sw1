"""Entidades del módulo notificaciones (Python puro)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum


class TipoAviso(StrEnum):
    PROCESO_COMPLETADO = "PROCESO_COMPLETADO"
    PROCESO_FALLIDO = "PROCESO_FALLIDO"
    REVISION_PENDIENTE = "REVISION_PENDIENTE"
    PROCESO_CANCELADO = "PROCESO_CANCELADO"
    CONSENTIMIENTO_REVOCADO = "CONSENTIMIENTO_REVOCADO"
    CUENTA_BLOQUEADA = "CUENTA_BLOQUEADA"
    CUENTA_DESBLOQUEADA = "CUENTA_DESBLOQUEADA"
    PRUEBA = "PRUEBA"


class CanalPush(StrEnum):
    WEB_PUSH = "WEB_PUSH"
    FCM = "FCM"


class EstadoEntrega(StrEnum):
    PENDIENTE = "PENDIENTE"
    ENVIADA = "ENVIADA"
    FALLIDA = "FALLIDA"


@dataclass
class Aviso:
    id: str
    usuario_id: str
    tipo: TipoAviso
    titulo: str
    cuerpo: str
    enlace: str | None
    creado_en: datetime
    proceso_id: str | None = None
    proyecto_id: str | None = None
    estado_proceso: str | None = None
    leido_en: datetime | None = None


@dataclass
class Dispositivo:
    """Destino de push: una suscripción Web Push de un navegador o un token FCM de un celular."""

    id: str
    usuario_id: str
    canal: CanalPush
    destino: str
    creado_en: datetime
    p256dh: str | None = None
    auth: str | None = None
    plataforma: str | None = None
    nombre: str | None = None
    activo: bool = True
    ultimo_uso_en: datetime | None = None


@dataclass
class Entrega:
    id: str
    aviso_id: str
    dispositivo_id: str
    estado: EstadoEntrega
    creada_en: datetime
    intentos: int = 0
    proximo_intento_en: datetime | None = None
    enviada_en: datetime | None = None
    error: str | None = None


@dataclass
class Preferencias:
    usuario_id: str
    push_habilitado: bool = True
    tipos_silenciados: frozenset[TipoAviso] = field(default_factory=frozenset)


@dataclass(frozen=True)
class MensajePush:
    aviso_id: str
    tipo: TipoAviso
    titulo: str
    cuerpo: str
    enlace: str | None
    urgente: bool
    proceso_id: str | None = None


@dataclass(frozen=True)
class ResultadoEnvio:
    ok: bool
    dispositivo_invalido: bool = False
    reintentable: bool = False
    error: str | None = None


@dataclass(frozen=True)
class EntregaPendiente:
    """Lo que el despachador necesita para enviar una entrega."""

    entrega: Entrega
    dispositivo: Dispositivo
    mensaje: MensajePush
