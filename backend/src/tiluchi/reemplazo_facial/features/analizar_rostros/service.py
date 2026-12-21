"""Caso de uso y flujo RF-36: detectar rostros en video y almacenar miniaturas como activos."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from tiluchi.activos_multimedia import api as activos_api
from tiluchi.orquestacion_procesos import api as procesos_api
from tiluchi.reemplazo_facial.domain.puertos import DetectorRostrosPort
from tiluchi.shared.domain.enums import JobType, MediaAssetKind
from tiluchi.shared.domain.errores import ValidationError


class PasoAnalizarRostros:
    nombre = "analizar_rostros"
    requiere_gpu = True
    duracion_estimada_segundos = 25

    def __init__(self, detector: DetectorRostrosPort) -> None:
        self._detector = detector

    def ejecutar(self, contexto: Any) -> None:
        contexto.verificar_cancelado()
        video_id = str(contexto.entrada["video_activo_id"])
        intervalo = float(contexto.entrada.get("intervalo_segundos", 2.0))
        max_rostros = int(contexto.entrada.get("max_rostros", 12))

        video_dto, video_bytes = activos_api.leer_bytes_activo(video_id)
        contexto.reportar_progreso(25, "Analizando rostros presentes en el video...")
        detectados = self._detector.detectar(
            video_dto.nombre_archivo,
            video_bytes,
            intervalo_segundos=intervalo,
            max_rostros=max_rostros,
        )
        contexto.verificar_cancelado()

        rostros_salida: list[dict[str, Any]] = []
        miniaturas_ids: list[str] = []
        for rostro in detectados:
            mini_activo_id: str | None = None
            if rostro.miniatura_bytes:
                mini = activos_api.crear_activo_generado(
                    proyecto_id=contexto.proyecto_id,
                    usuario_id=contexto.usuario_id,
                    tipo=MediaAssetKind.FACE_SWAP_PREVIEW_IMAGE,
                    nombre_archivo=f"rostro_{rostro.indice}_f{rostro.frame_referencia}.jpg",
                    tipo_mime="image/jpeg",
                    contenido=rostro.miniatura_bytes,
                    metadatos={
                        "video_activo_id": video_id,
                        "frame_referencia": rostro.frame_referencia,
                        "posicion_rostro": rostro.posicion_rostro,
                    },
                )
                mini_activo_id = mini.id
                miniaturas_ids.append(mini.id)

            rostros_salida.append(
                {
                    "id": rostro.indice,
                    "frame_referencia": rostro.frame_referencia,
                    "posicion_rostro": rostro.posicion_rostro,
                    "segundo": rostro.segundo,
                    "apariciones": rostro.apariciones,
                    "confianza": rostro.confianza,
                    "bbox": rostro.bbox,
                    "miniatura_activo_id": mini_activo_id,
                }
            )

        contexto.resultado.update(
            {
                "video_activo_id": video_id,
                "cantidad": len(rostros_salida),
                "rostros": rostros_salida,
                "miniaturas_activo_ids": miniaturas_ids,
            }
        )
        contexto.reportar_progreso(100, f"Se detectaron {len(rostros_salida)} rostro(s).")


class FlujoAnalisisRostros:
    tipo = JobType.ANALYZE_VIDEO_FACES
    requiere_gpu = True

    def __init__(self, detector: DetectorRostrosPort) -> None:
        self._pasos = [PasoAnalizarRostros(detector)]

    def validar(
        self, proyecto_id: str, usuario_id: str, entrada: dict[str, Any]
    ) -> tuple[dict[str, Any], list[str]]:
        video_id = str(entrada.get("video_activo_id", "")).strip()
        if not video_id:
            raise ValidationError("Se requiere video_activo_id.", code="VIDEO_REQUIRED")
        activos_api.obtener_activo_listo(
            video_id,
            proyecto_id=proyecto_id,
            usuario_id=usuario_id,
            tipos_permitidos={
                MediaAssetKind.ORIGINAL_VIDEO,
                MediaAssetKind.FACE_SWAP_SOURCE_VIDEO,
                MediaAssetKind.KARAOKE_PERFORMANCE_VIDEO,
            },
        )
        return (
            {
                "video_activo_id": video_id,
                "intervalo_segundos": float(entrada.get("intervalo_segundos", 2.0)),
                "max_rostros": int(entrada.get("max_rostros", 12)),
            },
            [video_id],
        )

    def pasos(self) -> Sequence[Any]:
        return self._pasos


class ServicioAnalizarRostros:
    def ejecutar(
        self,
        *,
        proyecto_id: str,
        usuario_id: str,
        video_activo_id: str,
        intervalo_segundos: float = 2.0,
        max_rostros: int = 12,
    ) -> procesos_api.ProcesoDTO:
        return procesos_api.crear_proceso(
            proyecto_id=proyecto_id,
            usuario_id=usuario_id,
            tipo=JobType.ANALYZE_VIDEO_FACES,
            entrada={
                "video_activo_id": video_activo_id,
                "intervalo_segundos": intervalo_segundos,
                "max_rostros": max_rostros,
            },
        )
