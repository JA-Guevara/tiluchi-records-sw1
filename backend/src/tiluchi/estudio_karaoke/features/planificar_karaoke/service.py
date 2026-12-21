"""Casos de uso y flujos RF-24, RF-25, RF-28–RF-32, RF-35: separación y karaoke completo."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any

from tiluchi.activos_multimedia import api as activos_api
from tiluchi.estudio_karaoke.domain.entidades import (
    EstiloKaraoke,
    PistasSeparadas,
    SegmentoLetra,
)
from tiluchi.estudio_karaoke.domain.puertos import (
    RenderizadorKaraokePort,
    SeparadorVozPort,
    TranscriptorPort,
)
from tiluchi.estudio_karaoke.domain.subtitulos import (
    alinear_letra_manual,
    combinar_traducciones,
    generar_ass,
    generar_lrc,
    generar_srt,
)
from tiluchi.orquestacion_procesos import api as procesos_api
from tiluchi.shared.domain.enums import JobType, MediaAssetKind
from tiluchi.shared.domain.errores import (
    ExternalGatewayError,
    ServiceUnavailableError,
    ValidationError,
)


def _separar_con_respaldo(
    separador: SeparadorVozPort,
    nombre_archivo: str,
    audio_bytes: bytes,
    calidad: str,
    respaldo_automatico: bool = True,
) -> tuple[PistasSeparadas, bool]:
    modelo_primario = "roformer" if calidad == "alta" else "demucs"
    try:
        return separador.separar(nombre_archivo, audio_bytes, modelo=modelo_primario), False
    except (ServiceUnavailableError, ExternalGatewayError):
        # IA_SEPARACION_RESPALDO: si RoFormer falla, el backend decide reintentar con Demucs.
        if modelo_primario == "roformer" and respaldo_automatico:
            return separador.separar(nombre_archivo, audio_bytes, modelo="demucs"), True
        raise


class PasoSepararVoz:
    nombre = "separar_voz"
    requiere_gpu = True
    duracion_estimada_segundos = 45

    def __init__(self, separador: SeparadorVozPort, respaldo_automatico: bool = True) -> None:
        self._separador = separador
        self._respaldo_automatico = respaldo_automatico

    def ejecutar(self, contexto: Any) -> None:
        contexto.verificar_cancelado()
        audio_id = str(contexto.entrada["audio_activo_id"])
        if bool(contexto.entrada.get("solo_subtitulos", False)):
            contexto.estado_intermedio.update(
                {
                    "audio_base_activo_id": audio_id,
                    "solo_subtitulos": True,
                }
            )
            contexto.reportar_progreso(
                100, "Modo solo letra: se conserva la canción original sin separar voz."
            )
            return

        calidad = str(contexto.entrada.get("calidad_separacion", "alta"))
        activo, audio_bytes = activos_api.leer_bytes_activo(audio_id)

        contexto.reportar_progreso(20, "Separando voz e instrumental en IA local...")
        pistas, uso_respaldo = _separar_con_respaldo(
            self._separador,
            activo.nombre_archivo,
            audio_bytes,
            calidad,
            respaldo_automatico=self._respaldo_automatico,
        )
        contexto.verificar_cancelado()

        base = Path(activo.nombre_archivo).stem
        voz_dto = activos_api.crear_activo_generado(
            proyecto_id=contexto.proyecto_id,
            usuario_id=contexto.usuario_id,
            tipo=MediaAssetKind.VOCAL_STEM,
            nombre_archivo=f"{base}_voz.wav",
            tipo_mime="audio/wav",
            contenido=pistas.voz_bytes,
            duracion_segundos=activo.duracion_segundos,
            metadatos={
                "modelo": pistas.modelo_usado,
                "respaldo_usado": uso_respaldo,
                "origen_activo_id": audio_id,
            },
        )
        inst_dto = activos_api.crear_activo_generado(
            proyecto_id=contexto.proyecto_id,
            usuario_id=contexto.usuario_id,
            tipo=MediaAssetKind.INSTRUMENTAL_STEM,
            nombre_archivo=f"{base}_instrumental.wav",
            tipo_mime="audio/wav",
            contenido=pistas.instrumental_bytes,
            duracion_segundos=activo.duracion_segundos,
            metadatos={
                "modelo": pistas.modelo_usado,
                "respaldo_usado": uso_respaldo,
                "origen_activo_id": audio_id,
            },
        )
        contexto.estado_intermedio.update(
            {
                "voz_activo_id": voz_dto.id,
                "instrumental_activo_id": inst_dto.id,
                "modelo_separacion": pistas.modelo_usado,
                "respaldo_separacion_usado": uso_respaldo,
            }
        )
        contexto.resultado.update(
            {
                "voz_activo_id": voz_dto.id,
                "instrumental_activo_id": inst_dto.id,
                "modelo_separacion": pistas.modelo_usado,
                "respaldo_separacion_usado": uso_respaldo,
            }
        )
        contexto.reportar_progreso(100, "Pistas de voz e instrumental generadas.")


class PasoTranscribirYAlinear:
    nombre = "transcribir_letra"
    requiere_gpu = True
    duracion_estimada_segundos = 30

    def __init__(self, transcriptor: TranscriptorPort) -> None:
        self._transcriptor = transcriptor

    def ejecutar(self, contexto: Any) -> None:
        contexto.verificar_cancelado()
        fuente = str(contexto.entrada.get("transcribir_desde", "original"))
        solo_subtitulos = bool(contexto.entrada.get("solo_subtitulos", False))
        voz_id = contexto.estado_intermedio.get("voz_activo_id")
        if not solo_subtitulos and fuente == "voz_separada" and voz_id:
            origen_id = str(voz_id)
            etiqueta_fuente = "voz aislada"
        else:
            origen_id = str(contexto.entrada["audio_activo_id"])
            etiqueta_fuente = "audio original completo"
        fuente_dto, fuente_bytes = activos_api.leer_bytes_activo(origen_id)

        estilo = EstiloKaraoke.desde_dict(contexto.entrada.get("estilo"))
        idioma = contexto.entrada.get("idioma")
        letra_manual = contexto.entrada.get("letra_manual")

        contexto.reportar_progreso(25, f"Transcribiendo letra desde {etiqueta_fuente} con Whisper...")
        trans = self._transcriptor.transcribir(
            fuente_dto.nombre_archivo,
            fuente_bytes,
            idioma=idioma,
            traducir=estilo.mostrar_traduccion,
        )
        segmentos = trans.segmentos
        if letra_manual and str(letra_manual).strip():
            segmentos = alinear_letra_manual(
                str(letra_manual), segmentos, duracion_total=fuente_dto.duracion_segundos
            )
        if estilo.mostrar_traduccion and trans.segmentos_traducidos:
            segmentos = combinar_traducciones(segmentos, trans.segmentos_traducidos)

        segmentos_dict = [s.a_dict() for s in segmentos]
        datos_letra = {
            "idioma_detectado": trans.idioma,
            "texto_transcrito": trans.texto,
            "segmentos": segmentos_dict,
            "letra_revisada": False,
        }
        contexto.estado_intermedio.update(datos_letra)
        contexto.reportar_progreso(100, "Letra sincronizada lista.")

        if bool(contexto.entrada.get("pausar_revision_letra", True)):
            procesos_api.pausar_para_revision(
                "Revisa y ajusta la letra sincronizada antes de renderizar el video karaoke.",
                datos_revision=datos_letra,
            )


class PasoGenerarSubtitulos:
    nombre = "generar_subtitulos"
    requiere_gpu = False
    duracion_estimada_segundos = 3

    def ejecutar(self, contexto: Any) -> None:
        contexto.verificar_cancelado()
        segmentos_raw = contexto.estado_intermedio.get("segmentos") or []
        segmentos = [SegmentoLetra.desde_dict(s) for s in segmentos_raw if isinstance(s, dict)]
        estilo = EstiloKaraoke.desde_dict(contexto.entrada.get("estilo"))

        ass_texto = generar_ass(segmentos, estilo)
        lrc_texto = generar_lrc(segmentos)
        srt_texto = generar_srt(segmentos, incluir_traduccion=estilo.mostrar_traduccion)

        contexto.estado_intermedio.update(
            {
                "subtitulos_ass": ass_texto,
                "subtitulos_lrc": lrc_texto,
                "subtitulos_srt": srt_texto,
            }
        )
        contexto.resultado.update(
            {
                "idioma": contexto.estado_intermedio.get("idioma_detectado"),
                "cantidad_segmentos": len(segmentos),
                "formatos_subtitulos": ["ass", "lrc", "srt"],
            }
        )
        contexto.reportar_progreso(100, "Subtítulos ASS, LRC y SRT generados.")


class PasoRenderizarKaraoke:
    nombre = "renderizar_karaoke"
    requiere_gpu = False
    duracion_estimada_segundos = 35

    def __init__(self, renderizador: RenderizadorKaraokePort) -> None:
        self._renderizador = renderizador

    def ejecutar(self, contexto: Any) -> None:
        contexto.verificar_cancelado()
        audio_original_id = str(contexto.entrada["audio_activo_id"])
        solo_subtitulos = bool(contexto.entrada.get("solo_subtitulos", False))
        pista_id = (
            audio_original_id
            if solo_subtitulos or not contexto.estado_intermedio.get("instrumental_activo_id")
            else str(contexto.estado_intermedio["instrumental_activo_id"])
        )
        pista_dto, pista_bytes = activos_api.leer_bytes_activo(pista_id)

        estilo = EstiloKaraoke.desde_dict(contexto.entrada.get("estilo"))
        vol_guia = 0.0 if solo_subtitulos else float(contexto.entrada.get("volumen_voz_guia", 0.0))
        voz_bytes: bytes | None = None
        if vol_guia > 0.01 and contexto.estado_intermedio.get("voz_activo_id"):
            _, voz_bytes = activos_api.leer_bytes_activo(
                str(contexto.estado_intermedio["voz_activo_id"])
            )

        fondo_bytes: bytes | None = None
        fondo_ext: str | None = None
        if estilo.fondo_activo_id:
            fondo_dto, fondo_bytes = activos_api.leer_bytes_activo(estilo.fondo_activo_id)
            fondo_ext = Path(fondo_dto.nombre_archivo).suffix.lstrip(".")

        contexto.reportar_progreso(
            30,
            "Incrustando letra sincronizada sobre el vídeo..."
            if solo_subtitulos
            else "Renderizando video karaoke con FFmpeg...",
        )
        video_bytes = self._renderizador.renderizar_video_karaoke(
            instrumental_bytes=pista_bytes,
            subtitulos_ass=str(contexto.estado_intermedio.get("subtitulos_ass", "")),
            estilo=estilo,
            voz_guia_bytes=voz_bytes,
            volumen_voz_guia=vol_guia,
            fondo_bytes=fondo_bytes,
            fondo_extension=fondo_ext,
        )
        base = Path(pista_dto.nombre_archivo).stem.replace("_instrumental", "")
        sufijo = "con_letra" if solo_subtitulos else "karaoke"
        video_dto = activos_api.crear_activo_generado(
            proyecto_id=contexto.proyecto_id,
            usuario_id=contexto.usuario_id,
            tipo=MediaAssetKind.KARAOKE_VIDEO,
            nombre_archivo=f"{base}_{sufijo}.mp4",
            tipo_mime="video/mp4",
            contenido=video_bytes,
            duracion_segundos=pista_dto.duracion_segundos,
            metadatos={
                "estilo": estilo.a_dict(),
                "volumen_voz_guia": vol_guia,
                "solo_subtitulos": solo_subtitulos,
                "mantener_video_original": bool(
                    contexto.entrada.get("mantener_video_original", False)
                ),
                "origen_activo_id": audio_original_id,
            },
        )
        contexto.resultado.update(
            {
                "karaoke_video_activo_id": video_dto.id,
                "instrumental_activo_id": contexto.estado_intermedio.get("instrumental_activo_id"),
                "voz_activo_id": contexto.estado_intermedio.get("voz_activo_id"),
                "solo_subtitulos": solo_subtitulos,
            }
        )
        contexto.reportar_progreso(
            100, "Vídeo con letra listo." if solo_subtitulos else "Video karaoke listo."
        )


class FlujoSeparacionAudio:
    tipo = JobType.AUDIO_SEPARATION
    requiere_gpu = True

    def __init__(self, separador: SeparadorVozPort, respaldo_automatico: bool = True) -> None:
        self._pasos = [PasoSepararVoz(separador, respaldo_automatico)]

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
            tipos_permitidos={MediaAssetKind.ORIGINAL_AUDIO, MediaAssetKind.ORIGINAL_VIDEO},
        )
        calidad = str(entrada.get("calidad_separacion", "alta"))
        if calidad not in {"alta", "rapida"}:
            raise ValidationError("calidad_separacion debe ser 'alta' o 'rapida'.")
        return {"audio_activo_id": audio_id, "calidad_separacion": calidad}, [audio_id]

    def pasos(self) -> Sequence[Any]:
        return self._pasos


class FlujoKaraoke:
    tipo = JobType.GENERATE_KARAOKE
    requiere_gpu = True

    def __init__(
        self,
        *,
        separador: SeparadorVozPort,
        transcriptor: TranscriptorPort,
        renderizador: RenderizadorKaraokePort,
        respaldo_automatico: bool = True,
    ) -> None:
        self._pasos = [
            PasoSepararVoz(separador, respaldo_automatico),
            PasoTranscribirYAlinear(transcriptor),
            PasoGenerarSubtitulos(),
            PasoRenderizarKaraoke(renderizador),
        ]

    def validar(
        self, proyecto_id: str, usuario_id: str, entrada: dict[str, Any]
    ) -> tuple[dict[str, Any], list[str]]:
        audio_id = str(entrada.get("audio_activo_id", "")).strip()
        if not audio_id:
            raise ValidationError("Se requiere audio_activo_id.", code="AUDIO_REQUIRED")
        activo_fuente = activos_api.obtener_activo_listo(
            audio_id,
            proyecto_id=proyecto_id,
            usuario_id=usuario_id,
            tipos_permitidos={MediaAssetKind.ORIGINAL_AUDIO, MediaAssetKind.ORIGINAL_VIDEO},
        )
        calidad = str(entrada.get("calidad_separacion", "alta"))
        if calidad not in {"alta", "rapida"}:
            raise ValidationError("calidad_separacion debe ser 'alta' o 'rapida'.")

        solo_subtitulos = bool(entrada.get("solo_subtitulos", False))
        mantener_video_original = bool(entrada.get("mantener_video_original", False))
        transcribir_desde = str(entrada.get("transcribir_desde", "original"))
        if transcribir_desde not in {"original", "voz_separada"}:
            raise ValidationError("transcribir_desde debe ser 'original' o 'voz_separada'.")

        estilo_raw = dict(entrada.get("estilo") or {})
        if mantener_video_original and activo_fuente.tipo == MediaAssetKind.ORIGINAL_VIDEO:
            estilo_raw["tipo_fondo"] = "video"
            estilo_raw["fondo_activo_id"] = audio_id

        estilo = EstiloKaraoke.desde_dict(estilo_raw)
        refs = [audio_id]
        if estilo.fondo_activo_id and estilo.fondo_activo_id != audio_id:
            tipos_fondo = (
                {MediaAssetKind.PROJECT_COVER_IMAGE, MediaAssetKind.STORYBOARD_SCENE_IMAGE}
                if estilo.tipo_fondo == "imagen"
                else {
                    MediaAssetKind.ORIGINAL_VIDEO,
                    MediaAssetKind.VIDEO_CLIP,
                    MediaAssetKind.FINAL_VIDEOCLIP,
                }
            )
            activos_api.obtener_activo_listo(
                estilo.fondo_activo_id,
                proyecto_id=proyecto_id,
                usuario_id=usuario_id,
                tipos_permitidos=tipos_fondo,
            )
            refs.append(estilo.fondo_activo_id)

        vol_guia = float(entrada.get("volumen_voz_guia", 0.0))
        if not (0.0 <= vol_guia <= 1.0):
            raise ValidationError("volumen_voz_guia debe estar entre 0.0 y 1.0.")

        validada = {
            "audio_activo_id": audio_id,
            "calidad_separacion": calidad,
            "idioma": entrada.get("idioma"),
            "pausar_revision_letra": bool(entrada.get("pausar_revision_letra", True)),
            "letra_manual": entrada.get("letra_manual"),
            "volumen_voz_guia": vol_guia,
            "solo_subtitulos": solo_subtitulos,
            "mantener_video_original": mantener_video_original,
            "transcribir_desde": transcribir_desde,
            "estilo": estilo.a_dict(),
        }
        return validada, refs

    def pasos(self) -> Sequence[Any]:
        return self._pasos


class ServicioPlanificarKaraoke:
    def planificar_separacion(
        self,
        *,
        proyecto_id: str,
        usuario_id: str,
        audio_activo_id: str,
        calidad_separacion: str = "alta",
    ) -> procesos_api.ProcesoDTO:
        return procesos_api.crear_proceso(
            proyecto_id=proyecto_id,
            usuario_id=usuario_id,
            tipo=JobType.AUDIO_SEPARATION,
            entrada={
                "audio_activo_id": audio_activo_id,
                "calidad_separacion": calidad_separacion,
            },
        )

    def planificar_karaoke(
        self,
        *,
        proyecto_id: str,
        usuario_id: str,
        entrada: dict[str, Any],
    ) -> procesos_api.ProcesoDTO:
        return procesos_api.crear_proceso(
            proyecto_id=proyecto_id,
            usuario_id=usuario_id,
            tipo=JobType.GENERATE_KARAOKE,
            entrada=entrada,
        )
