"""Entidades y objetos de valor puros del dominio estudio_karaoke."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from tiluchi.shared.domain.errores import ValidationError

CalidadSeparacion = Literal["alta", "rapida"]
PosicionSubtitulo = Literal["inferior", "centro", "superior"]
TipoFondoKaraoke = Literal["color", "imagen", "video"]


@dataclass(frozen=True)
class PalabraSincronizada:
    texto: str
    inicio: float
    fin: float


@dataclass(frozen=True)
class SegmentoLetra:
    inicio: float
    fin: float
    texto: str
    palabras: list[PalabraSincronizada] = field(default_factory=list)
    traduccion: str | None = None

    def a_dict(self) -> dict[str, object]:
        return {
            "inicio": round(self.inicio, 3),
            "fin": round(self.fin, 3),
            "texto": self.texto,
            "traduccion": self.traduccion,
            "palabras": [
                {"texto": p.texto, "inicio": round(p.inicio, 3), "fin": round(p.fin, 3)}
                for p in self.palabras
            ],
        }

    @classmethod
    def desde_dict(cls, datos: dict[str, object]) -> "SegmentoLetra":
        inicio = float(datos.get("inicio", datos.get("start", 0.0)))
        fin = float(datos.get("fin", datos.get("end", inicio + 1.0)))
        if fin <= inicio:
            fin = inicio + 0.25
        texto = str(datos.get("texto", datos.get("text", ""))).strip()
        traduccion_raw = datos.get("traduccion")
        traduccion = str(traduccion_raw).strip() if traduccion_raw else None
        palabras_raw = datos.get("palabras") or datos.get("words") or []
        palabras: list[PalabraSincronizada] = []
        if isinstance(palabras_raw, list):
            for w in palabras_raw:
                if isinstance(w, dict):
                    w_txt = str(w.get("texto", w.get("word", ""))).strip()
                    if not w_txt:
                        continue
                    w_ini = float(w.get("inicio", w.get("start", inicio)))
                    w_fin = float(w.get("fin", w.get("end", w_ini + 0.2)))
                    palabras.append(
                        PalabraSincronizada(texto=w_txt, inicio=w_ini, fin=max(w_fin, w_ini + 0.05))
                    )
        return cls(
            inicio=inicio,
            fin=fin,
            texto=texto,
            palabras=palabras,
            traduccion=traduccion,
        )


@dataclass(frozen=True)
class EstiloKaraoke:
    fuente: str = "Arial"
    tamano_fuente: int = 44
    color_primario: str = "#FFD700"
    color_secundario: str = "#FFFFFF"
    color_contorno: str = "#000000"
    posicion: PosicionSubtitulo = "inferior"
    resaltado_por_palabra: bool = True
    cuenta_regresiva: bool = True
    tipo_fondo: TipoFondoKaraoke = "color"
    color_fondo: str = "#0F172A"
    fondo_activo_id: str | None = None
    mostrar_traduccion: bool = False

    def __post_init__(self) -> None:
        if not (16 <= self.tamano_fuente <= 120):
            raise ValidationError(
                "El tamaño de fuente debe estar entre 16 y 120.", code="INVALID_KARAOKE_STYLE"
            )
        if self.posicion not in {"inferior", "centro", "superior"}:
            raise ValidationError("Posición de subtítulo inválida.", code="INVALID_KARAOKE_STYLE")
        if self.tipo_fondo not in {"color", "imagen", "video"}:
            raise ValidationError("Tipo de fondo inválido.", code="INVALID_KARAOKE_STYLE")

    def a_dict(self) -> dict[str, object]:
        return {
            "fuente": self.fuente,
            "tamano_fuente": self.tamano_fuente,
            "color_primario": self.color_primario,
            "color_secundario": self.color_secundario,
            "color_contorno": self.color_contorno,
            "posicion": self.posicion,
            "resaltado_por_palabra": self.resaltado_por_palabra,
            "cuenta_regresiva": self.cuenta_regresiva,
            "tipo_fondo": self.tipo_fondo,
            "color_fondo": self.color_fondo,
            "fondo_activo_id": self.fondo_activo_id,
            "mostrar_traduccion": self.mostrar_traduccion,
        }

    @classmethod
    def desde_dict(cls, datos: dict[str, object] | None) -> "EstiloKaraoke":
        if not datos:
            return cls()
        return cls(
            fuente=str(datos.get("fuente", "Arial")),
            tamano_fuente=int(datos.get("tamano_fuente", 44)),
            color_primario=str(datos.get("color_primario", "#FFD700")),
            color_secundario=str(datos.get("color_secundario", "#FFFFFF")),
            color_contorno=str(datos.get("color_contorno", "#000000")),
            posicion=str(datos.get("posicion", "inferior")),  # type: ignore[arg-type]
            resaltado_por_palabra=bool(datos.get("resaltado_por_palabra", True)),
            cuenta_regresiva=bool(datos.get("cuenta_regresiva", True)),
            tipo_fondo=str(datos.get("tipo_fondo", "color")),  # type: ignore[arg-type]
            color_fondo=str(datos.get("color_fondo", "#0F172A")),
            fondo_activo_id=str(datos["fondo_activo_id"]) if datos.get("fondo_activo_id") else None,
            mostrar_traduccion=bool(datos.get("mostrar_traduccion", False)),
        )


@dataclass(frozen=True)
class PistasSeparadas:
    voz_bytes: bytes
    instrumental_bytes: bytes
    modelo_usado: str
    version_modelo: str


@dataclass(frozen=True)
class ResultadoTranscripcion:
    idioma: str
    texto: str
    segmentos: list[SegmentoLetra]
    texto_traducido: str | None = None
    segmentos_traducidos: list[SegmentoLetra] = field(default_factory=list)


@dataclass(frozen=True)
class OpcionesMezcla:
    volumen_voz: float = 1.0
    volumen_pista: float = 0.85
    desfase_ms: int = 0

    def __post_init__(self) -> None:
        if not (0.0 <= self.volumen_voz <= 2.0):
            raise ValidationError("volumen_voz debe estar entre 0.0 y 2.0.", code="INVALID_MIX")
        if not (0.0 <= self.volumen_pista <= 2.0):
            raise ValidationError("volumen_pista debe estar entre 0.0 y 2.0.", code="INVALID_MIX")
        if not (-3000 <= self.desfase_ms <= 3000):
            raise ValidationError(
                "desfase_ms debe estar entre -3000 y 3000 ms.", code="INVALID_MIX"
            )
