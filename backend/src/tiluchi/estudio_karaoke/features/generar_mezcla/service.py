"""Caso de uso y flujo RF-27 + RF-33: mezcla final y video de interpretación con desfase."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from tiluchi.activos_multimedia import api as activos_api
from tiluchi.estudio_karaoke.domain.entidades import OpcionesMezcla
from tiluchi.estudio_karaoke.domain.puertos import RenderizadorKaraokePort
from tiluchi.orquestacion_procesos import api as procesos_api
from tiluchi.shared.domain.enums import JobType, MediaAssetKind
from tiluchi.shared.domain.errores import ValidationError


class PasoMezclarInterpretacion:
    nombre = "mezclar_interpretacion"
    requiere_gpu = False
    duracion_estimada_segundos = 20

    def __init__(self, renderizador: RenderizadorKaraokePort) -> None:
        self._renderizador = renderizador

    def ejecutar(self, contexto: Any) -> None:
        contexto.verificar_cancelado()
        inst_id = str(contexto.entrada["instrumental_activo_id"])
        toma_id = str(contexto.entrada["toma_activo_id"])
        inst_dto, inst_bytes = activos_api.leer_bytes_activo(inst_id)
        toma_dto, toma_bytes = activos_api.leer_bytes_activo(toma_id)

        opciones = OpcionesMezcla(
            volumen_voz=float(contexto.entrada.get("volumen_voz", 1.0)),
            volumen_pista=float(contexto.entrada.get("volumen_pista", 0.85)),
            desfase_ms=int(contexto.entrada.get("desfase_ms", 0)),
        )
        es_video = toma_dto.tipo_mime.startswith("video/")
        contexto.reportar_progreso(35, "Sincronizando toma vocal con la pista instrumental...")
        salida_bytes, mime_salida = self._renderizador.mezclar_interpretacion(
            instrumental_bytes=inst_bytes,
            toma_bytes=toma_bytes,
            toma_es_video=es_video,
            opciones=opciones,
        )
        tipo_salida = (
            MediaAssetKind.KARAOKE_PERFORMANCE_VIDEO
            if mime_salida.startswith("video/")
            else MediaAssetKind.FINAL_MIX
        )
        ext = "mp4" if tipo_salida == MediaAssetKind.KARAOKE_PERFORMANCE_VIDEO else "mp3"
        dto = activos_api.crear_activo_generado(
            proyecto_id=contexto.proyecto_id,
            usuario_id=contexto.usuario_id,
            tipo=tipo_salida,
            nombre_archivo=f"interpretacion_final.{ext}",
            tipo_mime=mime_salida,
            contenido=salida_bytes,
            duracion_segundos=inst_dto.duracion_segundos,
            metadatos={
                "volumen_voz": opciones.volumen_voz,
                "volumen_pista": opciones.volumen_pista,
                "desfase_ms": opciones.desfase_ms,
            },
        )
        contexto.resultado.update(
            {
                "mezcla_activo_id": dto.id,
                "tipo_resultado": tipo_salida.value,
            }
        )
        contexto.reportar_progreso(100, "Mezcla final lista.")


class FlujoMezclaKaraoke:
    tipo = JobType.GENERATE_FINAL_MIX
    requiere_gpu = False

    def __init__(self, renderizador: RenderizadorKaraokePort) -> None:
        self._pasos = [PasoMezclarInterpretacion(renderizador)]

    def validar(
        self, proyecto_id: str, usuario_id: str, entrada: dict[str, Any]
    ) -> tuple[dict[str, Any], list[str]]:
        inst_id = str(entrada.get("instrumental_activo_id", "")).strip()
        toma_id = str(entrada.get("toma_activo_id", "")).strip()
        if not inst_id or not toma_id:
            raise ValidationError(
                "Se requieren instrumental_activo_id y toma_activo_id.",
                code="MIX_ASSETS_REQUIRED",
            )
        activos_api.obtener_activo_listo(
            inst_id,
            proyecto_id=proyecto_id,
            usuario_id=usuario_id,
            tipos_permitidos={MediaAssetKind.INSTRUMENTAL_STEM, MediaAssetKind.ORIGINAL_AUDIO},
        )
        activos_api.obtener_activo_listo(
            toma_id,
            proyecto_id=proyecto_id,
            usuario_id=usuario_id,
            tipos_permitidos={
                MediaAssetKind.RECORDED_TAKE,
                MediaAssetKind.ORIGINAL_AUDIO,
                MediaAssetKind.ORIGINAL_VIDEO,
                MediaAssetKind.KARAOKE_PERFORMANCE_VIDEO,
            },
        )
        opciones = OpcionesMezcla(
            volumen_voz=float(entrada.get("volumen_voz", 1.0)),
            volumen_pista=float(entrada.get("volumen_pista", 0.85)),
            desfase_ms=int(entrada.get("desfase_ms", 0)),
        )
        return (
            {
                "instrumental_activo_id": inst_id,
                "toma_activo_id": toma_id,
                "volumen_voz": opciones.volumen_voz,
                "volumen_pista": opciones.volumen_pista,
                "desfase_ms": opciones.desfase_ms,
            },
            [inst_id, toma_id],
        )

    def pasos(self) -> Sequence[Any]:
        return self._pasos


class ServicioGenerarMezcla:
    def ejecutar(
        self,
        *,
        proyecto_id: str,
        usuario_id: str,
        instrumental_activo_id: str,
        toma_activo_id: str,
        volumen_voz: float = 1.0,
        volumen_pista: float = 0.85,
        desfase_ms: int = 0,
    ) -> procesos_api.ProcesoDTO:
        return procesos_api.crear_proceso(
            proyecto_id=proyecto_id,
            usuario_id=usuario_id,
            tipo=JobType.GENERATE_FINAL_MIX,
            entrada={
                "instrumental_activo_id": instrumental_activo_id,
                "toma_activo_id": toma_activo_id,
                "volumen_voz": volumen_voz,
                "volumen_pista": volumen_pista,
                "desfase_ms": desfase_ms,
            },
        )
