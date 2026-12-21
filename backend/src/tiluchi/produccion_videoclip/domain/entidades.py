"""Entidades, estilos visuales y validaciones puras de produccion_videoclip (RF-46–RF-56)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from tiluchi.shared.domain.enums import EstiloMovimiento, FormatoVideo
from tiluchi.shared.domain.errores import ValidationError

ESTILOS_VISUALES: dict[str, str] = {
    "cinematografico": "cinematic film still, anamorphic lens, dramatic lighting, ultra detailed, 35mm",
    "animado": "stylized 2d anime illustration, vibrant cel shading, studio quality art",
    "acuarela": "delicate watercolor painting, expressive brush strokes, soft artistic texture",
    "neon": "neon synthwave aesthetic, glowing magenta and cyan lights, night city reflections",
    "vintage": "retro 1980s analog film grain, warm kodachrome tones, nostalgic atmosphere",
    "cyberpunk": "futuristic cyberpunk metropolis, rain reflections, volumetric lighting",
    "minimalista": "clean minimalist art direction, balanced composition, soft studio shadows",
}

NEGATIVE_PROMPT_BASE = (
    "blurry, low quality, deformed hands, extra fingers, watermark, signature, text, jpeg artifacts"
)


@dataclass(frozen=True)
class SeccionAudio:
    etiqueta: str
    inicio: float
    fin: float
    energia: float
    es_estribillo: bool = False

    def a_dict(self) -> dict[str, Any]:
        return {
            "etiqueta": self.etiqueta,
            "inicio": round(self.inicio, 2),
            "fin": round(self.fin, 2),
            "energia": round(self.energia, 3),
            "es_estribillo": self.es_estribillo,
        }


@dataclass(frozen=True)
class AnalisisAudio:
    duracion_segundos: float
    bpm: float
    energia_promedio: float
    secciones: list[SeccionAudio]
    metodo: str = "no_especificado"
    secciones_estimadas: bool = True

    def a_dict(self) -> dict[str, Any]:
        return {
            "duracion_segundos": round(self.duracion_segundos, 2),
            "bpm": round(self.bpm, 1),
            "energia_promedio": round(self.energia_promedio, 3),
            "secciones": [s.a_dict() for s in self.secciones],
            "metodo": self.metodo,
            "secciones_estimadas": self.secciones_estimadas,
        }


@dataclass
class EscenaGuion:
    indice: int
    titulo: str
    descripcion: str
    prompt_visual: str
    inicio_segundos: float
    fin_segundos: float
    movimiento: EstiloMovimiento = EstiloMovimiento.ZOOM
    imagen_propia_activo_id: str | None = None
    imagen_generada_activo_id: str | None = None
    clip_activo_id: str | None = None
    semilla: int | None = None
    reutilizar_escena_indice: int | None = None

    def __post_init__(self) -> None:
        if not self.prompt_visual.strip():
            raise ValidationError(
                f"La escena {self.indice} debe incluir un prompt visual.",
                code="EMPTY_SCENE_PROMPT",
            )
        if self.fin_segundos <= self.inicio_segundos:
            self.fin_segundos = round(self.inicio_segundos + 3.0, 2)

    @property
    def duracion(self) -> float:
        return max(1.0, round(self.fin_segundos - self.inicio_segundos, 2))

    def a_dict(self) -> dict[str, Any]:
        return {
            "indice": self.indice,
            "titulo": self.titulo,
            "descripcion": self.descripcion,
            "prompt_visual": self.prompt_visual,
            "inicio_segundos": round(self.inicio_segundos, 2),
            "fin_segundos": round(self.fin_segundos, 2),
            "movimiento": self.movimiento.value,
            "imagen_propia_activo_id": self.imagen_propia_activo_id,
            "imagen_generada_activo_id": self.imagen_generada_activo_id,
            "clip_activo_id": self.clip_activo_id,
            "semilla": self.semilla,
            "reutilizar_escena_indice": self.reutilizar_escena_indice,
        }

    @classmethod
    def desde_dict(cls, datos: dict[str, Any], indice_defecto: int = 0) -> "EscenaGuion":
        mov_raw = str(datos.get("movimiento", "zoom")).lower()
        try:
            mov = EstiloMovimiento(mov_raw)
        except ValueError:
            mov = EstiloMovimiento.ZOOM
        return cls(
            indice=int(datos.get("indice", indice_defecto)),
            titulo=str(datos.get("titulo") or f"Escena {indice_defecto + 1}").strip()[:120],
            descripcion=str(datos.get("descripcion") or "").strip()[:500],
            prompt_visual=str(datos.get("prompt_visual") or datos.get("prompt") or "cinematic scene").strip()[:800],
            inicio_segundos=max(0.0, float(datos.get("inicio_segundos", 0.0))),
            fin_segundos=max(1.0, float(datos.get("fin_segundos", 4.0))),
            movimiento=mov,
            imagen_propia_activo_id=(
                str(datos["imagen_propia_activo_id"])
                if datos.get("imagen_propia_activo_id")
                else None
            ),
            imagen_generada_activo_id=(
                str(datos["imagen_generada_activo_id"])
                if datos.get("imagen_generada_activo_id")
                else None
            ),
            clip_activo_id=str(datos["clip_activo_id"]) if datos.get("clip_activo_id") else None,
            semilla=int(datos["semilla"]) if datos.get("semilla") is not None else None,
            reutilizar_escena_indice=(
                int(datos["reutilizar_escena_indice"])
                if datos.get("reutilizar_escena_indice") is not None
                else None
            ),
        )


@dataclass
class GuionVideoclip:
    idea: str
    estilo_visual: str
    formato: FormatoVideo
    escenas: list[EscenaGuion] = field(default_factory=list)

    def validar_y_normalizar(self) -> None:
        if not self.escenas:
            raise ValidationError("El guion debe contener al menos una escena.", code="EMPTY_STORYBOARD")
        if len(self.escenas) > 24:
            raise ValidationError("El guion no puede superar 24 escenas.", code="TOO_MANY_SCENES")
        for idx, escena in enumerate(self.escenas):
            escena.indice = idx


def enriquecer_prompt_con_estilo(prompt_base: str, estilo_visual: str) -> str:
    sufijo = ESTILOS_VISUALES.get(estilo_visual, ESTILOS_VISUALES["cinematografico"])
    limpio = prompt_base.strip()
    if sufijo[:20].lower() in limpio.lower():
        return limpio
    return f"{limpio}, {sufijo}"


def formatear_subtitulos_srt_simple(segmentos_raw: list[dict[str, Any]]) -> str:
    def _ts(s: float) -> str:
        ms_tot = max(0, int(round(s * 1000)))
        h = ms_tot // 3600000
        m = (ms_tot % 3600000) // 60000
        sec = (ms_tot % 60000) // 1000
        ms = ms_tot % 1000
        return f"{h:02d}:{m:02d}:{sec:02d},{ms:03d}"

    bloques: list[str] = []
    for idx, seg in enumerate(segmentos_raw, start=1):
        texto = str(seg.get("texto", seg.get("text", ""))).strip()
        if not texto:
            continue
        ini = float(seg.get("inicio", seg.get("start", 0.0)))
        fin = max(ini + 0.3, float(seg.get("fin", seg.get("end", ini + 2.0))))
        bloques.append(f"{idx}\n{_ts(ini)} --> {_ts(fin)}\n{texto}")
    return "\n\n".join(bloques) + ("\n" if bloques else "")
