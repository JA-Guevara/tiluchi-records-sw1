"""Entidades, saneador, contexto y validación de acciones de asistente_creativo (RF-65–68, IA-03/06)."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Literal

from tiluchi.shared.domain.errores import ValidationError

RolMensaje = Literal["user", "assistant", "system"]

PANTALLAS_PERMITIDAS: frozenset[str] = frozenset(
    {
        "panel",
        "proyectos",
        "archivos",
        "karaoke",
        "videoclip",
        "reemplazo_facial",
        "procesos",
        "asistente",
        "perfil",
        "ayuda",
        "administracion",
    }
)

TIPOS_ACCION_PERMITIDOS: frozenset[str] = frozenset(
    {
        "abrir_pantalla",
        "crear_proyecto",
        "separar_audio",
        "aplicar_ideas_guion",
        "reintentar_proceso",
    }
)

PROMPT_SISTEMA_TILUCHI = (
    "Eres Tiluchi, el asistente creativo de TiluchiRecords. Ayudas a artistas independientes "
    "con producción de karaoke, guiones de videoclips, reemplazo facial autorizado, gestión de "
    "archivos y solución de errores de procesos. Responde siempre en español claro, sin jerga "
    "técnica innecesaria, breve y accionable (puedes usar listas cortas y negritas). "
    "Nunca inventes archivos ni procesos que no estén en el contexto. "
    "Ante saludos o charla general (como 'hola' o 'cómo estás'), responde de forma cercana y "
    "breve SIN incluir ningún bloque ```acciones. "
    "Incluye al final un bloque ```acciones únicamente cuando el usuario pida hacer una tarea "
    "concreta o necesite resolver un error o revisión pendiente, con una lista JSON de objetos "
    "{tipo, titulo, descripcion, parametros} usando solo: "
    "abrir_pantalla, crear_proyecto, separar_audio, aplicar_ideas_guion, reintentar_proceso."
)

_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_BLOQUE_ACCIONES_RE = re.compile(r"```acciones\s*(\[[\s\S]*?\])\s*```", re.IGNORECASE)
_BLOQUE_ACCIONES_ABIERTO_RE = re.compile(r"```acciones[\s\S]*$", re.IGNORECASE)
_MARCADOR_ACCIONES = "```acciones"


def sanear_mensaje_usuario(texto: str) -> str:
    limpio = _CONTROL_CHARS_RE.sub("", texto).strip()
    if not limpio:
        raise ValidationError("El mensaje no puede estar vacío.", code="EMPTY_MESSAGE")
    if len(limpio) > 4000:
        raise ValidationError("El mensaje supera el límite de 4000 caracteres.", code="MESSAGE_TOO_LONG")
    return limpio


def normalizar_pantalla(pantalla: str | None) -> str | None:
    if not pantalla:
        return None
    limpia = pantalla.strip().lower().replace("-", "_")
    return limpia if limpia in PANTALLAS_PERMITIDAS else None


@dataclass(frozen=True)
class ContextoPantalla:
    pantalla: str | None = None
    proyecto_id: str | None = None
    proceso_id: str | None = None


@dataclass(frozen=True)
class AccionSugerida:
    tipo: str
    titulo: str
    descripcion: str
    parametros: dict[str, Any] = field(default_factory=dict)


@dataclass
class MensajeAsistente:
    id: str
    conversacion_id: str
    rol: RolMensaje
    contenido: str
    proveedor: str | None
    creado_en: datetime


@dataclass
class ConversacionAsistente:
    id: str
    proyecto_id: str | None
    usuario_id: str
    titulo: str
    creado_en: datetime
    actualizado_en: datetime
    mensajes: list[MensajeAsistente] = field(default_factory=list)


@dataclass(frozen=True)
class PropuestaEscenaIdea:
    titulo: str
    descripcion: str
    prompt_visual: str
    movimiento: str = "zoom"


@dataclass(frozen=True)
class SugerenciaPublicacion:
    titulo: str
    descripcion: str
    etiquetas: list[str]
    proveedor: str


class FiltroStreamingAcciones:
    """Filtra en vivo el bloque ```acciones durante el streaming para no mostrar JSON crudo."""

    def __init__(self) -> None:
        self._pendiente = ""
        self._ocultando = False

    def procesar(self, fragmento: str) -> str:
        if self._ocultando or not fragmento:
            return ""
        self._pendiente += fragmento
        bajo = self._pendiente.lower()
        idx = bajo.find(_MARCADOR_ACCIONES)
        if idx != -1:
            visible = self._pendiente[:idx].rstrip()
            self._pendiente = ""
            self._ocultando = True
            return visible

        # Retener solo un posible prefijo incompleto de "```acciones" al final del búfer.
        retener = 0
        max_prefijo = min(len(self._pendiente), len(_MARCADOR_ACCIONES) - 1)
        for tam in range(max_prefijo, 0, -1):
            if _MARCADOR_ACCIONES.startswith(bajo[-tam:]):
                retener = tam
                break
        if retener:
            visible = self._pendiente[:-retener]
            self._pendiente = self._pendiente[-retener:]
            return visible
        visible = self._pendiente
        self._pendiente = ""
        return visible

    def finalizar(self) -> str:
        if self._ocultando or not self._pendiente:
            self._pendiente = ""
            return ""
        restante = self._pendiente.rstrip()
        self._pendiente = ""
        return restante


def extraer_acciones_de_respuesta(texto: str) -> tuple[str, list[dict[str, Any]]]:
    """Extrae un bloque ```acciones [...] ``` del texto del LLM y devuelve texto limpio + propuestas."""
    match = _BLOQUE_ACCIONES_RE.search(texto)
    if not match:
        limpio_sin_abierto = _BLOQUE_ACCIONES_ABIERTO_RE.sub("", texto).strip()
        return limpio_sin_abierto, []
    limpio = _BLOQUE_ACCIONES_RE.sub("", texto).strip()
    limpio = _BLOQUE_ACCIONES_ABIERTO_RE.sub("", limpio).strip()
    try:
        datos = json.loads(match.group(1))
    except ValueError:
        return limpio or texto.strip(), []
    if not isinstance(datos, list):
        return limpio or texto.strip(), []
    return limpio or texto.strip(), [item for item in datos if isinstance(item, dict)]


def validar_acciones(
    propuestas: list[dict[str, Any]],
    *,
    proyecto_id: str | None,
    audios_validos: set[str],
    procesos_reintentables: set[str],
    procesos_guion_editables: set[str],
) -> list[AccionSugerida]:
    """RNF-SEG-02: valida tipo permitido e IDs pertenecientes al usuario antes de devolver acciones."""
    validadas: list[AccionSugerida] = []
    claves_vistas: set[tuple[str, str]] = set()
    for p in propuestas:
        tipo = str(p.get("tipo") or "").strip()
        if tipo not in TIPOS_ACCION_PERMITIDOS:
            continue
        titulo = str(p.get("titulo") or "").strip()[:80]
        descripcion = str(p.get("descripcion") or "").strip()[:180]
        params = p.get("parametros") if isinstance(p.get("parametros"), dict) else {}
        if not titulo:
            continue

        limpios: dict[str, Any] = {}
        if tipo == "abrir_pantalla":
            ruta = str(params.get("ruta") or "").strip()
            if not ruta.startswith("/") or ".." in ruta:
                continue
            limpios = {"ruta": ruta[:160]}
        elif tipo == "crear_proyecto":
            nombre = str(params.get("titulo") or "").strip()[:120]
            if not nombre:
                continue
            limpios = {
                "titulo": nombre,
                "descripcion": str(params.get("descripcion") or "").strip()[:240],
            }
        elif tipo == "separar_audio":
            audio_id = str(params.get("audio_activo_id") or "").strip()
            proy = str(params.get("proyecto_id") or proyecto_id or "").strip()
            if not proy or proy != proyecto_id or audio_id not in audios_validos:
                continue
            calidad = str(params.get("calidad_separacion") or "alta").strip()
            if calidad not in {"alta", "rapida"}:
                calidad = "alta"
            limpios = {
                "proyecto_id": proy,
                "audio_activo_id": audio_id,
                "calidad_separacion": calidad,
            }
        elif tipo == "reintentar_proceso":
            proc_id = str(params.get("proceso_id") or "").strip()
            if proc_id not in procesos_reintentables:
                continue
            limpios = {"proceso_id": proc_id}
        elif tipo == "aplicar_ideas_guion":
            proc_id = str(params.get("proceso_id") or "").strip()
            proy = str(params.get("proyecto_id") or proyecto_id or "").strip()
            escenas = params.get("escenas")
            if (
                not proy
                or proy != proyecto_id
                or proc_id not in procesos_guion_editables
                or not isinstance(escenas, list)
                or not escenas
            ):
                continue
            limpios = {"proyecto_id": proy, "proceso_id": proc_id, "escenas": escenas[:8]}

        clave = (tipo, json.dumps(limpios, sort_keys=True, ensure_ascii=False))
        if clave in claves_vistas:
            continue
        claves_vistas.add(clave)
        validadas.append(
            AccionSugerida(
                tipo=tipo,
                titulo=titulo,
                descripcion=descripcion or "Confirmar para ejecutar esta acción.",
                parametros=limpios,
            )
        )
        if len(validadas) >= 3:
            break
    return validadas


def sugerir_acciones_contextuales(
    mensaje: str,
    *,
    pantalla: str | None,
    proyecto_id: str | None,
    primer_audio: tuple[str, str] | None,
    proceso_fallido: tuple[str, str] | None,
    proceso_revision: tuple[str, str, str] | None,
) -> list[AccionSugerida]:
    """Propone acciones confirmables deterministas a partir del estado real del usuario."""
    bajo = mensaje.lower()
    sugerencias: list[AccionSugerida] = []

    if proceso_revision and any(
        k in bajo for k in ("revis", "letra", "guion", "aprobar", "pendiente", "espera")
    ):
        proc_id, proy_id, tipo_proc = proceso_revision
        ruta = (
            f"/proyectos/{proy_id}/karaoke"
            if "KARAOKE" in tipo_proc
            else f"/proyectos/{proy_id}/videoclip"
            if "VIDEOCLIP" in tipo_proc or "STORYBOARD" in tipo_proc
            else f"/proyectos/{proy_id}/procesos?proceso={proc_id}"
        )
        sugerencias.append(
            AccionSugerida(
                tipo="abrir_pantalla",
                titulo="Abrir revisión pendiente",
                descripcion="Te lleva directo a revisar y aprobar el paso pendiente.",
                parametros={"ruta": ruta},
            )
        )

    if proceso_fallido and any(
        k in bajo for k in ("fall", "error", "reintent", "solucion", "problema", "por que")
    ):
        proc_id, nombre_proc = proceso_fallido
        sugerencias.append(
            AccionSugerida(
                tipo="reintentar_proceso",
                titulo=f"Reintentar {nombre_proc}",
                descripcion="Vuelve a encolar el proceso fallido con los mismos parámetros.",
                parametros={"proceso_id": proc_id},
            )
        )

    if proyecto_id and primer_audio and any(
        k in bajo for k in ("separar", "instrumental", "karaoke", "voz", "pista")
    ):
        audio_id, nombre_audio = primer_audio
        sugerencias.append(
            AccionSugerida(
                tipo="separar_audio",
                titulo=f"Separar voz de {nombre_audio[:32]}",
                descripcion="Inicia la separación en máxima calidad para obtener voz e instrumental.",
                parametros={
                    "proyecto_id": proyecto_id,
                    "audio_activo_id": audio_id,
                    "calidad_separacion": "alta",
                },
            )
        )

    if not proyecto_id and any(k in bajo for k in ("nuevo proyecto", "crear proyecto", "empezar")):
        sugerencias.append(
            AccionSugerida(
                tipo="crear_proyecto",
                titulo="Crear nuevo proyecto",
                descripcion="Crea un proyecto listo para subir tus archivos y producir.",
                parametros={
                    "titulo": "Nueva producción Tiluchi",
                    "descripcion": "Creado con ayuda de Tiluchi.",
                },
            )
        )

    if proyecto_id and pantalla != "videoclip" and "videoclip" in bajo:
        sugerencias.append(
            AccionSugerida(
                tipo="abrir_pantalla",
                titulo="Ir a Videoclip del proyecto",
                descripcion="Abre la pantalla de producción de videoclip de este proyecto.",
                parametros={"ruta": f"/proyectos/{proyecto_id}/videoclip"},
            )
        )

    return sugerencias[:3]
