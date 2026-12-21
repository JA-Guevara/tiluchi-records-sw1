"""Contenedor local del módulo produccion_videoclip."""

from __future__ import annotations

from dataclasses import dataclass

from tiluchi.produccion_videoclip.domain.puertos import (
    AnalizadorAudioPort,
    AnimadorEscenaPort,
    CompositorVideoclipPort,
    GeneradorImagenPort,
    GuionistaPort,
)
from tiluchi.produccion_videoclip.features.planificar_videoclip.service import (
    FlujoAnalizarAudio,
    FlujoProduccionVideoclip,
    ServicioPlanificarVideoclip,
)
from tiluchi.produccion_videoclip.features.regenerar_escena.service import (
    ServicioRegenerarEscena,
)
from tiluchi.produccion_videoclip.features.revisar_guion.service import ServicioRevisarGuion
from tiluchi.produccion_videoclip.infrastructure.adaptador_ia import (
    AnimadorEscenaServidorModelos,
    GeneradorImagenServidorModelos,
)
from tiluchi.produccion_videoclip.infrastructure.analizador_audio import AnalizadorAudioLocal
from tiluchi.produccion_videoclip.infrastructure.compositor_ffmpeg import (
    CompositorVideoclipFfmpeg,
)
from tiluchi.produccion_videoclip.infrastructure.guionista_llm import GuionistaLLM
from tiluchi.shared.infrastructure.ia_local.cliente_servidor_modelos import (
    ClienteServidorModelos,
)
from tiluchi.shared.infrastructure.llm.cadena import CadenaLLM


@dataclass
class EstadoProduccionVideoclip:
    analizador: AnalizadorAudioPort
    guionista: GuionistaPort
    generador_imagen: GeneradorImagenPort
    animador_svd: AnimadorEscenaPort
    compositor: CompositorVideoclipPort
    svd_habilitado: bool = False


_estado: EstadoProduccionVideoclip | None = None


def configurar(
    *,
    ffmpeg_path: str | None = None,
    cliente_ia: ClienteServidorModelos,
    cadena_llm: CadenaLLM,
    analizador: AnalizadorAudioPort | None = None,
    guionista: GuionistaPort | None = None,
    generador_imagen: GeneradorImagenPort | None = None,
    animador_svd: AnimadorEscenaPort | None = None,
    compositor: CompositorVideoclipPort | None = None,
    svd_habilitado: bool = False,
) -> EstadoProduccionVideoclip:
    global _estado
    _estado = EstadoProduccionVideoclip(
        analizador=analizador or AnalizadorAudioLocal(ffmpeg_path),
        guionista=guionista or GuionistaLLM(cadena_llm),
        generador_imagen=generador_imagen or GeneradorImagenServidorModelos(cliente_ia),
        animador_svd=animador_svd or AnimadorEscenaServidorModelos(cliente_ia),
        compositor=compositor or CompositorVideoclipFfmpeg(ffmpeg_path),
        svd_habilitado=svd_habilitado,
    )
    return _estado


def obtener_estado() -> EstadoProduccionVideoclip:
    if _estado is None:
        raise RuntimeError("El módulo produccion_videoclip no ha sido configurado.")
    return _estado


def construir_flujos() -> list[object]:
    e = obtener_estado()
    return [
        FlujoAnalizarAudio(e.analizador),
        FlujoProduccionVideoclip(
            analizador=e.analizador,
            guionista=e.guionista,
            generador_imagen=e.generador_imagen,
            animador_svd=e.animador_svd,
            compositor=e.compositor,
            svd_habilitado=e.svd_habilitado,
        ),
    ]


def servicio_planificar_videoclip() -> ServicioPlanificarVideoclip:
    return ServicioPlanificarVideoclip()


def servicio_revisar_guion() -> ServicioRevisarGuion:
    return ServicioRevisarGuion()


def servicio_regenerar_escena() -> ServicioRegenerarEscena:
    return ServicioRegenerarEscena(generador_imagen=obtener_estado().generador_imagen)
