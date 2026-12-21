"""Casos de uso y flujos RF-46–RF-56: análisis, guion, imágenes, animación y composición."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from tiluchi.activos_multimedia import api as activos_api
from tiluchi.orquestacion_procesos import api as procesos_api
from tiluchi.produccion_videoclip.domain.entidades import (
    ESTILOS_VISUALES,
)
from tiluchi.produccion_videoclip.domain.puertos import (
    AnalizadorAudioPort,
    AnimadorEscenaPort,
    CompositorVideoclipPort,
    GeneradorImagenPort,
    GuionistaPort,
)
from tiluchi.produccion_videoclip.features.planificar_videoclip.pasos.analizar import (
    PasoAnalizarAudio,
)
from tiluchi.produccion_videoclip.features.planificar_videoclip.pasos.animacion import (
    PasoAnimarEscenas,
)
from tiluchi.produccion_videoclip.features.planificar_videoclip.pasos.composicion import (
    PasoComponerVideoclip,
)
from tiluchi.produccion_videoclip.features.planificar_videoclip.pasos.guion import PasoGenerarGuion
from tiluchi.produccion_videoclip.features.planificar_videoclip.pasos.imagenes import (
    PasoGenerarImagenesEscenas,
)
from tiluchi.shared.domain.enums import (
    EstiloMovimiento,
    FormatoVideo,
    JobType,
    MediaAssetKind,
)
from tiluchi.shared.domain.errores import ValidationError


class FlujoAnalizarAudio:
    tipo = JobType.ANALYZE_AUDIO
    requiere_gpu = False

    def __init__(self, analizador: AnalizadorAudioPort) -> None:
        self._pasos = [PasoAnalizarAudio(analizador)]

    def validar(
        self, proyecto_id: str, usuario_id: str, entrada: dict[str, Any]
    ) -> tuple[dict[str, Any], list[str]]:
        audio_id = str(entrada.get("audio_activo_id", "")).strip()
        if not audio_id:
            raise ValidationError("Se requiere audio_activo_id.", code="AUDIO_REQUIRED")
        activos_api.obtener_activo_listo(
            audio_id,
            proyecto_id=proyecto_id,
            usuario_id=usuario_id,
            tipos_permitidos={
                MediaAssetKind.ORIGINAL_AUDIO,
                MediaAssetKind.FINAL_MIX,
                MediaAssetKind.INSTRUMENTAL_STEM,
            },
        )
        return {"audio_activo_id": audio_id}, [audio_id]

    def pasos(self) -> Sequence[Any]:
        return self._pasos


class FlujoProduccionVideoclip:
    tipo = JobType.PRODUCE_VIDEOCLIP
    requiere_gpu = True

    def __init__(
        self,
        *,
        analizador: AnalizadorAudioPort,
        guionista: GuionistaPort,
        generador_imagen: GeneradorImagenPort,
        animador_svd: AnimadorEscenaPort,
        compositor: CompositorVideoclipPort,
        svd_habilitado: bool = True,
    ) -> None:
        self._pasos = [
            PasoAnalizarAudio(analizador),
            PasoGenerarGuion(guionista),
            PasoGenerarImagenesEscenas(generador_imagen),
            PasoAnimarEscenas(
                animador_svd=animador_svd, compositor=compositor, svd_habilitado=svd_habilitado
            ),
            PasoComponerVideoclip(compositor),
        ]

    def validar(
        self, proyecto_id: str, usuario_id: str, entrada: dict[str, Any]
    ) -> tuple[dict[str, Any], list[str]]:
        audio_id = str(entrada.get("audio_activo_id", "")).strip()
        idea = str(entrada.get("prompt_idea", "")).strip()
        if not audio_id or len(idea) < 3:
            raise ValidationError(
                "Se requieren audio_activo_id y una idea de videoclip (mínimo 3 caracteres).",
                code="VIDEOCLIP_INPUT_INVALID",
            )
        activos_api.obtener_activo_listo(
            audio_id,
            proyecto_id=proyecto_id,
            usuario_id=usuario_id,
            tipos_permitidos={
                MediaAssetKind.ORIGINAL_AUDIO,
                MediaAssetKind.FINAL_MIX,
                MediaAssetKind.INSTRUMENTAL_STEM,
            },
        )
        estilo = str(entrada.get("estilo_visual", "cinematografico")).lower()
        if estilo not in ESTILOS_VISUALES:
            permitidos = ", ".join(sorted(ESTILOS_VISUALES))
            raise ValidationError(
                f"Estilo visual '{estilo}' no soportado. Opciones: {permitidos}.",
                code="INVALID_VISUAL_STYLE",
            )
        formato = FormatoVideo(str(entrada.get("formato", "16:9")))
        movimiento = EstiloMovimiento(str(entrada.get("movimiento_defecto", "zoom")))

        refs = [audio_id]
        escenas_iniciales = entrada.get("escenas_iniciales")
        if escenas_iniciales:
            for item in escenas_iniciales:
                img_propia = item.get("imagen_propia_activo_id") if isinstance(item, dict) else None
                if img_propia:
                    activos_api.obtener_activo_listo(
                        str(img_propia),
                        proyecto_id=proyecto_id,
                        usuario_id=usuario_id,
                        tipos_permitidos={
                            MediaAssetKind.PROJECT_COVER_IMAGE,
                            MediaAssetKind.STORYBOARD_SCENE_IMAGE,
                            MediaAssetKind.FACE_SWAP_SOURCE_IMAGE,
                        },
                    )
                    refs.append(str(img_propia))

        validada = {
            "audio_activo_id": audio_id,
            "prompt_idea": idea,
            "estilo_visual": estilo,
            "formato": formato.value,
            "movimiento_defecto": movimiento.value,
            "pausar_revision_guion": bool(entrada.get("pausar_revision_guion", True)),
            "pausar_revision_imagenes": bool(entrada.get("pausar_revision_imagenes", True)),
            "conservar_escenas": bool(entrada.get("conservar_escenas", False)),
            "incluir_subtitulos": bool(entrada.get("incluir_subtitulos", False)),
            "karaoke_proceso_id": entrada.get("karaoke_proceso_id"),
            "escenas_iniciales": escenas_iniciales,
        }
        return validada, refs

    def pasos(self) -> Sequence[Any]:
        return self._pasos


class ServicioPlanificarVideoclip:
    def analizar_audio(
        self, *, proyecto_id: str, usuario_id: str, audio_activo_id: str
    ) -> procesos_api.ProcesoDTO:
        return procesos_api.crear_proceso(
            proyecto_id=proyecto_id,
            usuario_id=usuario_id,
            tipo=JobType.ANALYZE_AUDIO,
            entrada={"audio_activo_id": audio_activo_id},
        )

    def planificar_videoclip(
        self, *, proyecto_id: str, usuario_id: str, entrada: dict[str, Any]
    ) -> procesos_api.ProcesoDTO:
        return procesos_api.crear_proceso(
            proyecto_id=proyecto_id,
            usuario_id=usuario_id,
            tipo=JobType.PRODUCE_VIDEOCLIP,
            entrada=entrada,
        )
