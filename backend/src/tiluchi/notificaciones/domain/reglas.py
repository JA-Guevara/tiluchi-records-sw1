"""Reglas de negocio de los avisos: qué evento genera qué aviso, cuándo va por push y reintentos."""

from __future__ import annotations

from datetime import datetime, timedelta

from tiluchi.notificaciones.domain.entidades import (
    Aviso,
    CanalPush,
    Dispositivo,
    Entrega,
    EstadoEntrega,
    MensajePush,
    Preferencias,
    TipoAviso,
)
from tiluchi.shared.domain.eventos import EventoDominio
from tiluchi.shared.domain.tipos import nuevo_id

NOMBRES_PROCESO: dict[str, str] = {
    "AUDIO_SEPARATION": "Separación de voz",
    "GENERATE_FINAL_MIX": "Mezcla final",
    "GENERATE_KARAOKE": "Karaoke",
    "ANALYZE_VIDEO_FACES": "Análisis de rostros",
    "FACE_SWAP_PREVIEW": "Vista previa del reemplazo facial",
    "FACE_SWAP": "Reemplazo facial",
    "ANALYZE_AUDIO": "Análisis de la canción",
    "GENERATE_STORYBOARD": "Guion del videoclip",
    "GENERATE_VIDEO_CLIPS": "Escenas del videoclip",
    "COMPOSE_VIDEOCLIP": "Montaje del videoclip",
    "PRODUCE_VIDEOCLIP": "Videoclip",
}

EVENTOS_CON_AVISO: tuple[str, ...] = (
    "procesos.completado",
    "procesos.fallido",
    "procesos.esperando_usuario",
    "procesos.cancelado",
    "reemplazo_facial.consentimiento_revocado",
    "admin.usuario_bloqueado",
    "admin.usuario_desbloqueado",
)

# Los que el propio usuario provoca no se envían por push por defecto: ya los está viendo.
TIPOS_SOLO_BANDEJA: frozenset[TipoAviso] = frozenset({TipoAviso.PROCESO_CANCELADO})
TIPOS_URGENTES: frozenset[TipoAviso] = frozenset(
    {TipoAviso.PROCESO_FALLIDO, TipoAviso.REVISION_PENDIENTE, TipoAviso.CUENTA_BLOQUEADA}
)
TIPOS_CONFIGURABLES: tuple[TipoAviso, ...] = (
    TipoAviso.PROCESO_COMPLETADO,
    TipoAviso.PROCESO_FALLIDO,
    TipoAviso.REVISION_PENDIENTE,
    TipoAviso.CONSENTIMIENTO_REVOCADO,
)

# Tres intentos en total: el primero y dos reintentos (a los 30 s y a los 2 min).
ESPERAS_REINTENTO = (timedelta(seconds=30), timedelta(minutes=2))
MAX_INTENTOS = len(ESPERAS_REINTENTO) + 1
LIMITE_TEXTO_ERROR = 300


def _nombre_proceso(tipo: object) -> str:
    return NOMBRES_PROCESO.get(str(tipo or ""), "Proceso")


def enlace_proceso(proyecto_id: str | None, proceso_id: str | None) -> str | None:
    if not proyecto_id or not proceso_id:
        return None
    return f"/proyectos/{proyecto_id}/procesos?proceso={proceso_id}"


def construir_aviso(evento: EventoDominio, ahora: datetime) -> Aviso | None:
    """Traduce un evento de dominio a un aviso para su dueño, o None si no corresponde."""
    if evento.nombre not in EVENTOS_CON_AVISO:
        return None
    # En los eventos de administración el afectado es el usuario del recurso, no el administrador.
    usuario = evento.recurso_id if evento.nombre.startswith("admin.") else evento.usuario_id
    if not usuario:
        return None
    datos = evento.datos or {}
    proyecto_id = datos.get("proyecto_id")
    nombre = _nombre_proceso(datos.get("tipo"))
    es_proceso = evento.recurso_tipo == "proceso"
    proceso_id = evento.recurso_id if es_proceso else None

    if evento.nombre == "procesos.completado":
        tipo, titulo, cuerpo, estado = (
            TipoAviso.PROCESO_COMPLETADO,
            f"Terminó: {nombre}",
            "Toca para ver el resultado.",
            "COMPLETED",
        )
    elif evento.nombre == "procesos.fallido":
        motivo = str(datos.get("mensaje_error") or "Ocurrió un error inesperado.")
        tipo, titulo, cuerpo, estado = (
            TipoAviso.PROCESO_FALLIDO,
            f"Falló: {nombre}",
            motivo[:200],
            "FAILED",
        )
    elif evento.nombre == "procesos.esperando_usuario":
        tipo, titulo, estado = TipoAviso.REVISION_PENDIENTE, f"Para revisar: {nombre}", "WAITING_USER"
        cuerpo = str(datos.get("mensaje") or "El proceso espera tu revisión para continuar.")[:200]
    elif evento.nombre == "procesos.cancelado":
        tipo, titulo, cuerpo, estado = (
            TipoAviso.PROCESO_CANCELADO,
            f"Cancelado: {nombre}",
            "El proceso se detuvo a pedido tuyo.",
            "CANCELLED",
        )
    elif evento.nombre == "reemplazo_facial.consentimiento_revocado":
        tipo, titulo, cuerpo, estado = (
            TipoAviso.CONSENTIMIENTO_REVOCADO,
            "Consentimiento revocado",
            "Se borraron los datos de rostros asociados a ese consentimiento.",
            None,
        )
    elif evento.nombre == "admin.usuario_bloqueado":
        tipo, titulo, cuerpo, estado = (
            TipoAviso.CUENTA_BLOQUEADA,
            "Tu cuenta fue bloqueada",
            "Un administrador bloqueó tu cuenta. Contáctalo si crees que es un error.",
            None,
        )
    else:  # admin.usuario_desbloqueado
        tipo, titulo, cuerpo, estado = (
            TipoAviso.CUENTA_DESBLOQUEADA,
            "Tu cuenta fue desbloqueada",
            "Ya puedes volver a usar TiluchiRecords.",
            None,
        )

    return Aviso(
        id=nuevo_id(),
        usuario_id=usuario,
        tipo=tipo,
        titulo=titulo,
        cuerpo=cuerpo,
        enlace=enlace_proceso(proyecto_id, proceso_id) if es_proceso else None,
        creado_en=ahora,
        proceso_id=proceso_id,
        proyecto_id=proyecto_id,
        estado_proceso=estado,
    )


def aviso_de_prueba(usuario_id: str, ahora: datetime) -> Aviso:
    return Aviso(
        id=nuevo_id(),
        usuario_id=usuario_id,
        tipo=TipoAviso.PRUEBA,
        titulo="Notificaciones activadas",
        cuerpo="Así se verán los avisos de TiluchiRecords en este dispositivo.",
        enlace="/perfil",
        creado_en=ahora,
    )


def debe_enviar_push(tipo: TipoAviso, preferencias: Preferencias) -> bool:
    if tipo == TipoAviso.PRUEBA:
        return True
    if not preferencias.push_habilitado or tipo in TIPOS_SOLO_BANDEJA:
        return False
    return tipo not in preferencias.tipos_silenciados


def mensaje_de(aviso: Aviso) -> MensajePush:
    return MensajePush(
        aviso_id=aviso.id,
        tipo=aviso.tipo,
        titulo=aviso.titulo,
        cuerpo=aviso.cuerpo,
        enlace=aviso.enlace,
        urgente=aviso.tipo in TIPOS_URGENTES,
        proceso_id=aviso.proceso_id,
    )


def siguiente_intento(intentos_hechos: int, ahora: datetime) -> datetime | None:
    """Espera creciente según los intentos ya hechos; None cuando ya no se debe reintentar."""
    if intentos_hechos < 1 or intentos_hechos >= MAX_INTENTOS:
        return None
    return ahora + ESPERAS_REINTENTO[intentos_hechos - 1]


def recortar_error(texto: str | None) -> str | None:
    return texto[:LIMITE_TEXTO_ERROR] if texto else None


def planificar_entregas(
    aviso: Aviso,
    preferencias: Preferencias,
    dispositivos: list[Dispositivo],
    canales_activos: set[CanalPush],
    ahora: datetime,
) -> list[Entrega]:
    """Una entrega pendiente por dispositivo activo cuyo canal esté encendido."""
    if not debe_enviar_push(aviso.tipo, preferencias):
        return []
    return [
        Entrega(
            id=nuevo_id(),
            aviso_id=aviso.id,
            dispositivo_id=d.id,
            estado=EstadoEntrega.PENDIENTE,
            creada_en=ahora,
            proximo_intento_en=ahora,
        )
        for d in dispositivos
        if d.activo and d.canal in canales_activos
    ]
