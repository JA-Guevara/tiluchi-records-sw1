from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class EscenaInicialEntrada(BaseModel):
    titulo: str = Field(min_length=1, max_length=120)
    descripcion: str = Field(default="", max_length=500)
    prompt_visual: str = Field(min_length=3, max_length=800)
    inicio_segundos: float = Field(ge=0)
    fin_segundos: float = Field(gt=0)
    movimiento: Literal["zoom", "paneo", "svd"] = "zoom"
    imagen_propia_activo_id: str | None = None


class PlanificarVideoclipEntrada(BaseModel):
    audio_activo_id: str
    prompt_idea: str = Field(min_length=3, max_length=1200)
    estilo_visual: str = Field(default="cinematografico", max_length=40)
    formato: Literal["16:9", "9:16", "1:1"] = "16:9"
    movimiento_defecto: Literal["zoom", "paneo", "svd"] = "zoom"
    pausar_revision_guion: bool = True
    pausar_revision_imagenes: bool = True
    conservar_escenas: bool = False
    incluir_subtitulos: bool = False
    karaoke_proceso_id: str | None = None
    escenas_iniciales: list[EscenaInicialEntrada] | None = None


class AnalizarAudioEntrada(BaseModel):
    audio_activo_id: str


class ProcesoVideoclipSalida(BaseModel):
    proceso_id: str
    proyecto_id: str
    tipo: str
    estado: str
    etapa_actual: str | None
    posicion_cola: int | None
    creado_en: datetime
