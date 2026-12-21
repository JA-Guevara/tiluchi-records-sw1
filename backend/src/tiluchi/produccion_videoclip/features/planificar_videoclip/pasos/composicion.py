"""Casos de uso y flujos RF-46–RF-56: análisis, guion, imágenes, animación y composición."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from tiluchi.activos_multimedia import api as activos_api
from tiluchi.orquestacion_procesos import api as procesos_api
from tiluchi.produccion_videoclip.domain.entidades import (
    EscenaGuion,
    formatear_subtitulos_srt_simple,
)
from tiluchi.produccion_videoclip.domain.puertos import (
    CompositorVideoclipPort,
)
from tiluchi.shared.domain.enums import (
    FormatoVideo,
    MediaAssetKind,
)


class PasoComponerVideoclip:
    nombre = "componer_videoclip"
    requiere_gpu = False
    duracion_estimada_segundos = 35

    def __init__(self, compositor: CompositorVideoclipPort) -> None:
        self._compositor = compositor

    def ejecutar(self, contexto: Any) -> None:
        contexto.verificar_cancelado()
        formato = FormatoVideo(str(contexto.entrada.get("formato", "16:9")))
        ancho, alto = formato.dimensiones
        audio_id = str(contexto.entrada["audio_activo_id"])
        audio_dto, audio_bytes = activos_api.leer_bytes_activo(audio_id)

        escenas = [
            EscenaGuion.desde_dict(e, idx)
            for idx, e in enumerate(contexto.estado_intermedio.get("escenas") or [])
        ]
        clips_bytes: list[bytes] = []
        clips_ids: list[str] = []
        for escena in escenas:
            if escena.clip_activo_id:
                _, clip_data = activos_api.leer_bytes_activo(escena.clip_activo_id)
                clips_bytes.append(clip_data)
                clips_ids.append(escena.clip_activo_id)

        subtitulos_srt: str | None = None
        if bool(contexto.entrada.get("incluir_subtitulos")) and contexto.entrada.get(
            "karaoke_proceso_id"
        ):
            karaoke_proc = procesos_api.obtener_proceso(
                str(contexto.entrada["karaoke_proceso_id"]),
                usuario_id=contexto.usuario_id,
            )
            segs = karaoke_proc.estado_intermedio.get("segmentos") or []
            if segs:
                subtitulos_srt = formatear_subtitulos_srt_simple(segs)

        contexto.reportar_progreso(40, "Componiendo videoclip final con música y escenas...")
        video_bytes = self._compositor.componer_videoclip(
            clips_bytes=clips_bytes,
            audio_bytes=audio_bytes,
            subtitulos_srt=subtitulos_srt,
            ancho=ancho,
            alto=alto,
        )
        base_audio = Path(audio_dto.nombre_archivo).stem
        final_dto = activos_api.crear_activo_generado(
            proyecto_id=contexto.proyecto_id,
            usuario_id=contexto.usuario_id,
            tipo=MediaAssetKind.FINAL_VIDEOCLIP,
            nombre_archivo=f"{base_audio}_videoclip.mp4",
            tipo_mime="video/mp4",
            contenido=video_bytes,
            duracion_segundos=audio_dto.duracion_segundos,
            metadatos={
                "formato": formato.value,
                "estilo_visual": contexto.entrada.get("estilo_visual"),
                "escenas": len(escenas),
                "con_subtitulos": bool(subtitulos_srt),
                "origen_activo_id": audio_id,
            },
        )

        # Por defecto limpiamos clips e imágenes generadas intermedias al terminar el montaje,
        # conservando siempre intactas las imágenes propias subidas por el usuario.
        conservar_escenas = bool(contexto.entrada.get("conservar_escenas", False))
        intermedios_limpiados = 0
        if not conservar_escenas:
            por_eliminar: set[str] = set(clips_ids)
            for escena in escenas:
                img_gen = escena.imagen_generada_activo_id
                if img_gen and img_gen != escena.imagen_propia_activo_id:
                    por_eliminar.add(img_gen)
                    escena.imagen_generada_activo_id = None
                escena.clip_activo_id = None
            if por_eliminar:
                intermedios_limpiados = activos_api.eliminar_activos_por_ids(list(por_eliminar))
            clips_ids = []

        contexto.resultado.update(
            {
                "videoclip_activo_id": final_dto.id,
                "clips_activo_ids": clips_ids,
                "escenas": [e.a_dict() for e in escenas],
                "con_subtitulos": bool(subtitulos_srt),
                "conservar_escenas": conservar_escenas,
                "intermedios_limpiados": intermedios_limpiados,
            }
        )
        contexto.reportar_progreso(100, "Videoclip final completado.")
