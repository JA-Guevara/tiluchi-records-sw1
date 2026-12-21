"""Puertos de dominio de reemplazo_facial (DIP + ISP)."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

from tiluchi.reemplazo_facial.domain.entidades import (
    ConsentimientoFacial,
    RostroDetectado,
)


class RepositorioConsentimientosPort(Protocol):
    def buscar_por_id(self, consentimiento_id: str) -> ConsentimientoFacial | None: ...
    def listar_por_proyecto(self, proyecto_id: str) -> list[ConsentimientoFacial]: ...
    def listar_por_usuario(self, usuario_id: str) -> list[ConsentimientoFacial]: ...
    def buscar_vigente_en_proyecto(
        self, proyecto_id: str, usuario_id: str
    ) -> ConsentimientoFacial | None: ...
    def guardar(self, consentimiento: ConsentimientoFacial) -> ConsentimientoFacial: ...
    def agregar_activos_asociados(
        self, consentimiento_id: str, activo_ids: list[str]
    ) -> None: ...
    def marcar_revocado(self, consentimiento_id: str, momento: datetime) -> None: ...
    def eliminar_de_usuario(self, usuario_id: str) -> int: ...


class DetectorRostrosPort(Protocol):
    def detectar(
        self,
        nombre_video: str,
        video_bytes: bytes,
        *,
        intervalo_segundos: float = 2.0,
        max_rostros: int = 12,
    ) -> list[RostroDetectado]: ...


class ReemplazadorRostrosPort(Protocol):
    def reemplazar_en_video(
        self,
        *,
        nombre_video: str,
        video_bytes: bytes,
        nombre_foto: str,
        foto_bytes: bytes,
        frame_referencia: int = 0,
        posicion_rostro: int = 0,
        modelo: str = "hyperswap_1a_256",
        modo_selector: str = "reference",
        distancia_rostro: float = 0.6,
    ) -> tuple[bytes, str]: ...


class ProcesadorVideoFacialPort(Protocol):
    """Puerto para extraer fotograma de vista previa (RF-40) y aplicar marca de agua IA (RF-44)."""

    def extraer_fotograma_video(self, video_bytes: bytes, *, frame_indice: int = 0) -> bytes: ...
    def aplicar_marca_agua_ia(self, video_bytes: bytes, *, etiqueta: str = "Generado con IA") -> bytes: ...
