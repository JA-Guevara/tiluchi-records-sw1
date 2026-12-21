"""Contenedor local del módulo activos_multimedia."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session, sessionmaker

from tiluchi.activos_multimedia.domain.puertos import (
    DescargadorExternoPort,
    LimitesUsuarioActivosPort,
    MedidorDuracionPort,
    RecortadorMediaPort,
    RepositorioActivosPort,
    VerificadorActivoEnUsoPort,
)
from tiluchi.activos_multimedia.features.cargar_muestra.service import ServicioCargarMuestra
from tiluchi.activos_multimedia.features.gestionar_activos.service import (
    ServicioGestionarActivos,
)
from tiluchi.activos_multimedia.features.importar_desde_enlace.service import (
    ServicioImportarDesdeEnlace,
)
from tiluchi.activos_multimedia.features.limpiar_temporales.service import (
    ServicioLimpiarTemporales,
)
from tiluchi.activos_multimedia.features.recortar_activo.service import ServicioRecortarActivo
from tiluchi.activos_multimedia.features.subir_activo.service import ServicioSubirActivo
from tiluchi.activos_multimedia.infrastructure.descargador_enlace import DescargadorExternoReal
from tiluchi.activos_multimedia.infrastructure.medidor_ffprobe import MedidorFfprobe
from tiluchi.activos_multimedia.infrastructure.recortador_ffmpeg import RecortadorFfmpeg
from tiluchi.activos_multimedia.infrastructure.repositorios import RepositorioActivosSql
from tiluchi.shared.domain.puertos import AlmacenamientoPort, BusEventosPort, RelojPort


@dataclass
class EstadoActivosMultimedia:
    activos: RepositorioActivosPort
    almacenamiento: AlmacenamientoPort
    reloj: RelojPort
    bus: BusEventosPort
    recortador: RecortadorMediaPort
    medidor: MedidorDuracionPort
    descargador: DescargadorExternoPort
    verificador_uso: VerificadorActivoEnUsoPort | None = None
    limites: LimitesUsuarioActivosPort | None = None


_estado: EstadoActivosMultimedia | None = None


def configurar(
    *,
    ffmpeg_path: str | None = None,
    ffprobe_path: str | None = None,
    medidor: MedidorDuracionPort | None = None,
    fabrica_sesiones: sessionmaker[Session],
    almacenamiento: AlmacenamientoPort,
    reloj: RelojPort,
    bus: BusEventosPort,
    recortador: RecortadorMediaPort | None = None,
    descargador: DescargadorExternoPort | None = None,
    verificador_uso: VerificadorActivoEnUsoPort | None = None,
    limites: LimitesUsuarioActivosPort | None = None,
) -> EstadoActivosMultimedia:
    global _estado
    _estado = EstadoActivosMultimedia(
        activos=RepositorioActivosSql(fabrica_sesiones),
        almacenamiento=almacenamiento,
        reloj=reloj,
        bus=bus,
        recortador=recortador or RecortadorFfmpeg(ffmpeg_path),
        medidor=medidor or MedidorFfprobe(ffprobe_path),
        descargador=descargador or DescargadorExternoReal(ffmpeg_path),
        verificador_uso=verificador_uso,
        limites=limites,
    )
    return _estado


def establecer_adaptadores(
    *,
    verificador_uso: VerificadorActivoEnUsoPort | None = None,
    limites: LimitesUsuarioActivosPort | None = None,
) -> None:
    estado = obtener_estado()
    if verificador_uso is not None:
        estado.verificador_uso = verificador_uso
    if limites is not None:
        estado.limites = limites


def obtener_estado() -> EstadoActivosMultimedia:
    if _estado is None:
        raise RuntimeError("El módulo activos_multimedia no ha sido configurado.")
    return _estado


def servicio_subir_activo() -> ServicioSubirActivo:
    e = obtener_estado()
    return ServicioSubirActivo(
        activos=e.activos,
        almacenamiento=e.almacenamiento,
        reloj=e.reloj,
        limites=e.limites,
        medidor=e.medidor,
    )


def servicio_gestionar_activos() -> ServicioGestionarActivos:
    e = obtener_estado()
    return ServicioGestionarActivos(
        activos=e.activos,
        almacenamiento=e.almacenamiento,
        bus=e.bus,
        verificador_uso=e.verificador_uso,
    )


def servicio_recortar_activo() -> ServicioRecortarActivo:
    e = obtener_estado()
    return ServicioRecortarActivo(
        activos=e.activos,
        almacenamiento=e.almacenamiento,
        recortador=e.recortador,
        reloj=e.reloj,
    )


def servicio_limpiar_temporales() -> ServicioLimpiarTemporales:
    e = obtener_estado()
    return ServicioLimpiarTemporales(
        activos=e.activos,
        almacenamiento=e.almacenamiento,
        reloj=e.reloj,
    )


def servicio_importar_desde_enlace() -> ServicioImportarDesdeEnlace:
    e = obtener_estado()
    return ServicioImportarDesdeEnlace(
        activos=e.activos,
        almacenamiento=e.almacenamiento,
        descargador=e.descargador,
        medidor=e.medidor,
        reloj=e.reloj,
        limites=e.limites,
    )


def servicio_cargar_muestra() -> ServicioCargarMuestra:
    e = obtener_estado()
    return ServicioCargarMuestra(
        activos=e.activos,
        almacenamiento=e.almacenamiento,
        reloj=e.reloj,
    )
