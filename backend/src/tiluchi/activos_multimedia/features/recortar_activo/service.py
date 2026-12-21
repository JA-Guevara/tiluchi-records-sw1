"""Caso de uso RF-22: recortar audio o video entre inicio y fin antes de procesarlo."""

from __future__ import annotations

from pathlib import Path

from tiluchi.activos_multimedia.domain.entidades import ActivoMultimedia
from tiluchi.activos_multimedia.domain.puertos import (
    RecortadorMediaPort,
    RepositorioActivosPort,
)
from tiluchi.activos_multimedia.domain.reglas import (
    es_recortable,
    sanitizar_nombre_archivo,
    validar_rango_recorte,
)
from tiluchi.shared.domain.enums import MediaAssetOrigin, MediaAssetStatus
from tiluchi.shared.domain.errores import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationError,
)
from tiluchi.shared.domain.puertos import AlmacenamientoPort, RelojPort
from tiluchi.shared.domain.tipos import nuevo_id


class ServicioRecortarActivo:
    def __init__(
        self,
        *,
        activos: RepositorioActivosPort,
        almacenamiento: AlmacenamientoPort,
        recortador: RecortadorMediaPort,
        reloj: RelojPort,
    ) -> None:
        self._activos = activos
        self._almacenamiento = almacenamiento
        self._recortador = recortador
        self._reloj = reloj

    def ejecutar(
        self,
        *,
        activo_id: str,
        usuario_id: str,
        inicio_segundos: float,
        fin_segundos: float,
        nombre_salida: str | None = None,
    ) -> ActivoMultimedia:
        origen = self._activos.buscar_por_id(activo_id)
        if origen is None:
            raise NotFoundError("Activo no encontrado.", code="ASSET_NOT_FOUND")
        if origen.usuario_id != usuario_id:
            raise ForbiddenError("No tienes permiso sobre este activo.", code="ASSET_FORBIDDEN")
        if origen.estado != MediaAssetStatus.READY:
            raise ConflictError("El archivo aún no está listo para recortar.", code="ASSET_NOT_READY")
        if not es_recortable(origen.tipo):
            raise ValidationError(
                "Solo se pueden recortar archivos de audio o video.",
                code="ASSET_NOT_TRIMMABLE",
            )

        validar_rango_recorte(inicio_segundos, fin_segundos, origen.duracion_segundos)
        datos_origen = self._almacenamiento.leer_bytes(origen.clave_objeto)
        ext = Path(origen.nombre_archivo).suffix.lstrip(".") or "mp4"
        recortado_bytes, duracion_real = self._recortador.recortar(
            datos_origen,
            extension=ext,
            inicio_segundos=inicio_segundos,
            fin_segundos=fin_segundos,
        )

        nuevo = nuevo_id()
        nombre_base = Path(origen.nombre_archivo).stem
        nombre_final = sanitizar_nombre_archivo(
            nombre_salida or f"{nombre_base}_recorte_{int(inicio_segundos)}_{int(fin_segundos)}.{ext}"
        )
        clave = f"proyectos/{origen.proyecto_id}/generados/{nuevo}_{nombre_final}"
        tamano = self._almacenamiento.guardar_bytes(clave, recortado_bytes, origen.tipo_mime)
        ahora = self._reloj.ahora()
        return self._activos.guardar(
            ActivoMultimedia(
                id=nuevo,
                proyecto_id=origen.proyecto_id,
                usuario_id=usuario_id,
                tipo=origen.tipo,
                origen=MediaAssetOrigin.GENERATED,
                estado=MediaAssetStatus.READY,
                nombre_archivo=nombre_final,
                tipo_mime=origen.tipo_mime,
                clave_objeto=clave,
                tamano_bytes=tamano,
                duracion_segundos=duracion_real,
                metadatos={
                    "origen_recorte_id": origen.id,
                    "inicio_segundos": inicio_segundos,
                    "fin_segundos": fin_segundos,
                },
                creado_en=ahora,
                actualizado_en=ahora,
            )
        )
