from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class EstiloKaraokeEntrada(BaseModel):
    fuente: str = Field(default="Arial", max_length=60)
    tamano_fuente: int = Field(default=44, ge=16, le=120)
    color_primario: str = Field(default="#FFD700", max_length=12)
    color_secundario: str = Field(default="#FFFFFF", max_length=12)
    color_contorno: str = Field(default="#000000", max_length=12)
    posicion: Literal["inferior", "centro", "superior"] = "inferior"
    resaltado_por_palabra: bool = True
    cuenta_regresiva: bool = True
    tipo_fondo: Literal["color", "imagen", "video"] = "color"
    color_fondo: str = Field(default="#0F172A", max_length=12)
    fondo_activo_id: str | None = None
    mostrar_traduccion: bool = False


class PlanificarSeparacionEntrada(BaseModel):
    audio_activo_id: str
    calidad_separacion: Literal["alta", "rapida"] = "alta"


class PlanificarKaraokeEntrada(BaseModel):
    audio_activo_id: str
    calidad_separacion: Literal["alta", "rapida"] = "alta"
    idioma: str | None = Field(default=None, max_length=12)
    pausar_revision_letra: bool = True
    letra_manual: str | None = Field(default=None, max_length=25000)
    volumen_voz_guia: float = Field(default=0.0, ge=0.0, le=1.0)
    solo_subtitulos: bool = False
    mantener_video_original: bool = False
    transcribir_desde: Literal["original", "voz_separada"] = "original"
    estilo: EstiloKaraokeEntrada = Field(default_factory=EstiloKaraokeEntrada)


class ProcesoKaraokeSalida(BaseModel):
    proceso_id: str
    proyecto_id: str
    tipo: str
    estado: str
    etapa_actual: str | None
    posicion_cola: int | None
    creado_en: datetime
