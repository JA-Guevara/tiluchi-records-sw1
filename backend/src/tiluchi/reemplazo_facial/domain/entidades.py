"""Entidades puras del dominio reemplazo_facial (RF-36–RF-45)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal

from tiluchi.shared.domain.errores import ValidationError

CalidadReemplazo = Literal["alta", "rapida"]
ModoSelectorRostro = Literal["reference", "one", "many"]
MODOS_SELECTOR_VALIDOS: tuple[str, ...] = ("reference", "one", "many")

MODELOS_REEMPLAZO: dict[str, str] = {
    "alta": "hyperswap_1a_256",
    "rapida": "inswapper_128_fp16",
}

TEXTO_CONSENTIMIENTO_OFICIAL = (
    "Declaro contar con autorización expresa de las personas cuya imagen aparece en el "
    "material subido, acepto el uso exclusivo para fines lícitos y comprendo que el "
    "resultado incluirá una marca visible y metadatos indicando que fue generado con IA."
)


@dataclass
class ConsentimientoFacial:
    id: str
    proyecto_id: str
    usuario_id: str
    aceptado: bool
    texto_consentimiento: str
    ip: str | None
    user_agent: str | None
    activos_asociados: list[str] = field(default_factory=list)
    revocado_en: datetime | None = None
    creado_en: datetime | None = None

    @property
    def esta_vigente(self) -> bool:
        return self.aceptado and self.revocado_en is None


@dataclass(frozen=True)
class ParReemplazo:
    foto_activo_id: str
    frame_referencia: int = 0
    posicion_rostro: int = 0

    def __post_init__(self) -> None:
        if not self.foto_activo_id.strip():
            raise ValidationError("Cada par debe indicar foto_activo_id.", code="PHOTO_REQUIRED")
        if self.frame_referencia < 0 or self.posicion_rostro < 0:
            raise ValidationError(
                "frame_referencia y posicion_rostro deben ser >= 0.", code="INVALID_FACE_TARGET"
            )

    def a_dict(self) -> dict[str, object]:
        return {
            "foto_activo_id": self.foto_activo_id,
            "frame_referencia": self.frame_referencia,
            "posicion_rostro": self.posicion_rostro,
        }


@dataclass(frozen=True)
class RostroDetectado:
    indice: int
    frame_referencia: int
    posicion_rostro: int
    segundo: float
    apariciones: int
    confianza: float
    bbox: list[float]
    miniatura_bytes: bytes | None = None
