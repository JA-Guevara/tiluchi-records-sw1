"""Contenedor local del módulo estudio_karaoke."""

from __future__ import annotations

from dataclasses import dataclass

from tiluchi.estudio_karaoke.domain.puertos import (
    RenderizadorKaraokePort,
    SeparadorVozPort,
    TranscriptorPort,
)
from tiluchi.estudio_karaoke.features.exportar_subtitulos.service import (
    ServicioExportarSubtitulos,
)
from tiluchi.estudio_karaoke.features.generar_mezcla.service import (
    FlujoMezclaKaraoke,
    ServicioGenerarMezcla,
)
from tiluchi.estudio_karaoke.features.planificar_karaoke.service import (
    FlujoKaraoke,
    FlujoSeparacionAudio,
    ServicioPlanificarKaraoke,
)
from tiluchi.estudio_karaoke.features.revisar_letra.service import ServicioRevisarLetra
from tiluchi.estudio_karaoke.infrastructure.adaptador_ia import (
    SeparadorServidorModelos,
    TranscriptorServidorModelos,
)
from tiluchi.estudio_karaoke.infrastructure.renderizador_ffmpeg import RenderizadorKaraokeFfmpeg
from tiluchi.shared.infrastructure.ia_local.cliente_servidor_modelos import (
    ClienteServidorModelos,
)


@dataclass
class EstadoEstudioKaraoke:
    separador: SeparadorVozPort
    transcriptor: TranscriptorPort
    renderizador: RenderizadorKaraokePort
    respaldo_separacion: bool = True


_estado: EstadoEstudioKaraoke | None = None


def configurar(
    *,
    ffmpeg_path: str | None = None,
    cliente_ia: ClienteServidorModelos,
    separador: SeparadorVozPort | None = None,
    transcriptor: TranscriptorPort | None = None,
    renderizador: RenderizadorKaraokePort | None = None,
    respaldo_separacion: bool = True,
) -> EstadoEstudioKaraoke:
    global _estado
    _estado = EstadoEstudioKaraoke(
        separador=separador or SeparadorServidorModelos(cliente_ia),
        transcriptor=transcriptor or TranscriptorServidorModelos(cliente_ia),
        renderizador=renderizador or RenderizadorKaraokeFfmpeg(ffmpeg_path),
        respaldo_separacion=respaldo_separacion,
    )
    return _estado


def obtener_estado() -> EstadoEstudioKaraoke:
    if _estado is None:
        raise RuntimeError("El módulo estudio_karaoke no ha sido configurado.")
    return _estado


def construir_flujos() -> list[object]:
    e = obtener_estado()
    return [
        FlujoSeparacionAudio(e.separador, e.respaldo_separacion),
        FlujoKaraoke(
            separador=e.separador,
            transcriptor=e.transcriptor,
            renderizador=e.renderizador,
            respaldo_automatico=e.respaldo_separacion,
        ),
        FlujoMezclaKaraoke(e.renderizador),
    ]


def servicio_planificar_karaoke() -> ServicioPlanificarKaraoke:
    return ServicioPlanificarKaraoke()


def servicio_revisar_letra() -> ServicioRevisarLetra:
    return ServicioRevisarLetra()


def servicio_generar_mezcla() -> ServicioGenerarMezcla:
    return ServicioGenerarMezcla()


def servicio_exportar_subtitulos() -> ServicioExportarSubtitulos:
    return ServicioExportarSubtitulos()
