"""Puertos de dominio para activos_multimedia (DIP + ISP)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Protocol

from tiluchi.activos_multimedia.domain.entidades import (
    ActivoMultimedia,
    LimitesActivoUsuario,
)
from tiluchi.shared.domain.enums import MediaAssetKind, MediaAssetOrigin


class RepositorioActivosPort(Protocol):
    def buscar_por_id(self, activo_id: str) -> ActivoMultimedia | None: ...
    def listar_por_proyecto(
        self,
        proyecto_id: str,
        *,
        origen: MediaAssetOrigin | None = None,
        tipo: MediaAssetKind | None = None,
    ) -> list[ActivoMultimedia]: ...
    def listar_huerfanos_antes_de(self, limite_fecha: datetime) -> list[ActivoMultimedia]: ...
    def listar_recientes_generados(
        self, usuario_id: str, limite: int = 10
    ) -> list[ActivoMultimedia]: ...
    def contar_por_proyectos(self, proyecto_ids: list[str]) -> dict[str, int]: ...
    def proyectos_con_tipo(self, usuario_id: str, tipo: MediaAssetKind) -> set[str]: ...
    def contar_referencias_clave(self, clave_objeto: str) -> int: ...
    def guardar(self, activo: ActivoMultimedia) -> ActivoMultimedia: ...
    def eliminar(self, activo_id: str) -> None: ...


class VerificadorActivoEnUsoPort(Protocol):
    """Puerto registrado desde config/contenedor.py para impedir borrar activos en procesos activos."""

    def esta_en_uso(self, activo_id: str) -> bool: ...


class LimitesUsuarioActivosPort(Protocol):
    """Puerto registrado desde config/contenedor.py para límites configurables por usuario (RF-73)."""

    def obtener_limites(self, usuario_id: str) -> LimitesActivoUsuario: ...


class RecortadorMediaPort(Protocol):
    """Puerto para recortar audio o video entre inicio y fin (RF-22)."""

    def recortar(
        self,
        contenido: bytes,
        *,
        extension: str,
        inicio_segundos: float,
        fin_segundos: float,
    ) -> tuple[bytes, float]: ...


class MedidorDuracionPort(Protocol):
    def medir(self, contenido: bytes, tipo_mime: str) -> float: ...


@dataclass(frozen=True)
class ResultadoDescargaExterna:
    contenido: bytes
    nombre_archivo: str
    tipo_mime: str
    titulo: str | None = None
    plataforma: str | None = None


class DescargadorExternoPort(Protocol):
    """Puerto para importar audio o video desde un enlace externo (HTTP directo o plataforma)."""

    def descargar(
        self,
        url: str,
        *,
        modo: Literal["audio", "video"],
        max_bytes: int,
    ) -> ResultadoDescargaExterna: ...
