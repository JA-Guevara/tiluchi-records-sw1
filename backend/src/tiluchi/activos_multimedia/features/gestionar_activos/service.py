"""Casos de uso RF-17 + RF-18 + RF-19 + RF-21: listar, descargar, ver inline y eliminar."""

from __future__ import annotations

from dataclasses import dataclass

from tiluchi.activos_multimedia.domain.entidades import ActivoMultimedia
from tiluchi.activos_multimedia.domain.puertos import (
    RepositorioActivosPort,
    VerificadorActivoEnUsoPort,
)
from tiluchi.proyectos_estudio import api as proyectos_api
from tiluchi.shared.domain.enums import (
    MediaAssetKind,
    MediaAssetOrigin,
    MediaAssetStatus,
)
from tiluchi.shared.domain.errores import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationError,
)
from tiluchi.shared.domain.eventos import EventoDominio
from tiluchi.shared.domain.puertos import AlmacenamientoPort, BusEventosPort


@dataclass(frozen=True)
class ResultadoUrlTemporal:
    activo: ActivoMultimedia
    url: str
    disposicion: str


class ServicioGestionarActivos:
    def __init__(
        self,
        *,
        activos: RepositorioActivosPort,
        almacenamiento: AlmacenamientoPort,
        bus: BusEventosPort,
        verificador_uso: VerificadorActivoEnUsoPort | None = None,
    ) -> None:
        self._activos = activos
        self._almacenamiento = almacenamiento
        self._bus = bus
        self._verificador_uso = verificador_uso

    def listar_de_proyecto(
        self,
        proyecto_id: str,
        usuario_id: str,
        *,
        origen: str | None = None,
        tipo: str | None = None,
    ) -> list[ActivoMultimedia]:
        proyectos_api.verificar_propiedad(proyecto_id, usuario_id)
        origen_enum: MediaAssetOrigin | None = None
        tipo_enum: MediaAssetKind | None = None
        if origen:
            try:
                origen_enum = MediaAssetOrigin(origen)
            except ValueError as exc:
                raise ValidationError(f"Origen inválido: '{origen}'.", code="INVALID_ORIGIN") from exc
        if tipo:
            try:
                tipo_enum = MediaAssetKind(tipo)
            except ValueError as exc:
                raise ValidationError(f"Tipo inválido: '{tipo}'.", code="INVALID_KIND") from exc
        return self._activos.listar_por_proyecto(
            proyecto_id, origen=origen_enum, tipo=tipo_enum
        )

    def _obtener_propio(self, activo_id: str, usuario_id: str) -> ActivoMultimedia:
        activo = self._activos.buscar_por_id(activo_id)
        if activo is None:
            raise NotFoundError("Activo multimedia no encontrado.", code="ASSET_NOT_FOUND")
        if activo.usuario_id != usuario_id:
            raise ForbiddenError("No tienes permiso sobre este activo.", code="ASSET_FORBIDDEN")
        return activo

    def obtener_url(
        self,
        activo_id: str,
        usuario_id: str,
        *,
        disposicion: str = "attachment",
    ) -> ResultadoUrlTemporal:
        activo = self._obtener_propio(activo_id, usuario_id)
        if activo.estado != MediaAssetStatus.READY:
            raise ConflictError(
                "El archivo aún no ha sido confirmado o falló al subirse.",
                code="ASSET_NOT_READY",
            )
        url = self._almacenamiento.url_descarga_firmada(
            activo.clave_objeto,
            activo.nombre_archivo,
            disposicion=disposicion,
        )
        return ResultadoUrlTemporal(activo=activo, url=url, disposicion=disposicion)

    def eliminar(self, activo_id: str, usuario_id: str) -> None:
        activo = self._obtener_propio(activo_id, usuario_id)
        if self._verificador_uso is not None and self._verificador_uso.esta_en_uso(activo.id):
            raise ConflictError(
                "No se puede eliminar el archivo porque un proceso activo lo está utilizando.",
                code="ASSET_IN_USE",
            )
        referencias = self._activos.contar_referencias_clave(activo.clave_objeto)
        self._activos.eliminar(activo.id)
        if referencias <= 1:
            self._almacenamiento.eliminar_objeto(activo.clave_objeto)
        self._bus.publicar(
            EventoDominio(
                nombre="activos.eliminado",
                usuario_id=usuario_id,
                recurso_tipo="activo",
                recurso_id=activo.id,
                datos={"proyecto_id": activo.proyecto_id, "tipo": activo.tipo.value},
            )
        )
