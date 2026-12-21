"""Caso de uso y flujo RF-40: vista previa de un fotograma antes de procesar el video completo."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from tiluchi.activos_multimedia import api as activos_api
from tiluchi.orquestacion_procesos import api as procesos_api
from tiluchi.reemplazo_facial.domain.entidades import (
    MODELOS_REEMPLAZO,
    MODOS_SELECTOR_VALIDOS,
)
from tiluchi.reemplazo_facial.domain.puertos import (
    ProcesadorVideoFacialPort,
    ReemplazadorRostrosPort,
    RepositorioConsentimientosPort,
)
from tiluchi.shared.domain.enums import JobType, MediaAssetKind
from tiluchi.shared.domain.errores import ForbiddenError, ValidationError


class PasoGenerarVistaPreviaFacial:
    nombre = "vista_previa_facial"
    requiere_gpu = True
    duracion_estimada_segundos = 15

    def __init__(
        self,
        *,
        reemplazador: ReemplazadorRostrosPort,
        procesador_video: ProcesadorVideoFacialPort,
        consentimientos: RepositorioConsentimientosPort,
    ) -> None:
        self._reemplazador = reemplazador
        self._procesador = procesador_video
        self._consentimientos = consentimientos

    def ejecutar(self, contexto: Any) -> None:
        contexto.verificar_cancelado()
        video_id = str(contexto.entrada["video_activo_id"])
        foto_id = str(contexto.entrada["foto_activo_id"])
        frame = int(contexto.entrada.get("frame_referencia", 0))
        posicion = int(contexto.entrada.get("posicion_rostro", 0))
        calidad = str(contexto.entrada.get("calidad", "rapida"))
        modelo = MODELOS_REEMPLAZO.get(calidad, "inswapper_128_fp16")
        modo_selector = str(contexto.entrada.get("modo_selector", "reference"))
        distancia_rostro = float(contexto.entrada.get("distancia_rostro", 0.6))
        consentimiento_id = str(contexto.entrada["consentimiento_id"])

        video_dto, video_bytes = activos_api.leer_bytes_activo(video_id)
        foto_dto, foto_bytes = activos_api.leer_bytes_activo(foto_id)

        contexto.reportar_progreso(25, "Extrayendo fotograma objetivo para vista previa...")
        fotograma_bytes = self._procesador.extraer_fotograma_video(
            video_bytes, frame_indice=frame
        )
        activo_original = activos_api.crear_activo_generado(
            proyecto_id=contexto.proyecto_id,
            usuario_id=contexto.usuario_id,
            tipo=MediaAssetKind.FACE_SWAP_PREVIEW_IMAGE,
            nombre_archivo=f"original_f{frame}.jpg",
            tipo_mime="image/jpeg",
            contenido=fotograma_bytes,
            metadatos={
                "video_activo_id": video_id,
                "frame_referencia": frame,
                "es_fotograma_original": True,
                "generado_con_ia": False,
            },
        )

        contexto.reportar_progreso(60, "Aplicando reemplazo de rostro en el fotograma...")
        preview_bytes, modelo_usado = self._reemplazador.reemplazar_en_video(
            nombre_video=f"frame_{frame}.jpg",
            video_bytes=fotograma_bytes,
            nombre_foto=foto_dto.nombre_archivo,
            foto_bytes=foto_bytes,
            frame_referencia=0,
            posicion_rostro=posicion,
            modelo=modelo,
            modo_selector=modo_selector,
            distancia_rostro=distancia_rostro,
        )

        activo_preview = activos_api.crear_activo_generado(
            proyecto_id=contexto.proyecto_id,
            usuario_id=contexto.usuario_id,
            tipo=MediaAssetKind.FACE_SWAP_PREVIEW_IMAGE,
            nombre_archivo=f"vista_previa_f{frame}.jpg",
            tipo_mime="image/jpeg",
            contenido=preview_bytes,
            metadatos={
                "video_activo_id": video_id,
                "foto_activo_id": foto_id,
                "fotograma_original_activo_id": activo_original.id,
                "frame_referencia": frame,
                "modelo": modelo_usado,
                "generado_con_ia": True,
            },
        )
        self._consentimientos.agregar_activos_asociados(
            consentimiento_id, [foto_id, activo_original.id, activo_preview.id]
        )
        contexto.resultado.update(
            {
                "fotograma_original_activo_id": activo_original.id,
                "vista_previa_activo_id": activo_preview.id,
                "modelo": modelo_usado,
                "frame_referencia": frame,
            }
        )
        contexto.reportar_progreso(100, "Vista previa generada.")


class FlujoVistaPreviaFacial:
    tipo = JobType.FACE_SWAP_PREVIEW
    requiere_gpu = True

    def __init__(
        self,
        *,
        reemplazador: ReemplazadorRostrosPort,
        procesador_video: ProcesadorVideoFacialPort,
        consentimientos: RepositorioConsentimientosPort,
    ) -> None:
        self._consentimientos = consentimientos
        self._pasos = [
            PasoGenerarVistaPreviaFacial(
                reemplazador=reemplazador,
                procesador_video=procesador_video,
                consentimientos=consentimientos,
            )
        ]

    def validar(
        self, proyecto_id: str, usuario_id: str, entrada: dict[str, Any]
    ) -> tuple[dict[str, Any], list[str]]:
        video_id = str(entrada.get("video_activo_id", "")).strip()
        foto_id = str(entrada.get("foto_activo_id", "")).strip()
        if not video_id or not foto_id:
            raise ValidationError(
                "Se requieren video_activo_id y foto_activo_id.", code="FACE_SWAP_INPUT_REQUIRED"
            )
        consentimiento = (
            self._consentimientos.buscar_por_id(str(entrada["consentimiento_id"]))
            if entrada.get("consentimiento_id")
            else self._consentimientos.buscar_vigente_en_proyecto(proyecto_id, usuario_id)
        )
        if (
            consentimiento is None
            or consentimiento.proyecto_id != proyecto_id
            or consentimiento.usuario_id != usuario_id
            or not consentimiento.esta_vigente
        ):
            raise ForbiddenError(
                "Se requiere un consentimiento vigente antes de generar la vista previa.",
                code="CONSENT_REQUIRED",
            )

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
        activos_api.obtener_activo_listo(
            foto_id,
            proyecto_id=proyecto_id,
            usuario_id=usuario_id,
            tipos_permitidos={
                MediaAssetKind.FACE_SWAP_SOURCE_IMAGE,
                MediaAssetKind.PROJECT_COVER_IMAGE,
            },
        )
        calidad = str(entrada.get("calidad", "rapida"))
        if calidad not in MODELOS_REEMPLAZO:
            raise ValidationError("calidad debe ser 'alta' o 'rapida'.")
        modo_selector = str(entrada.get("modo_selector", "reference"))
        if modo_selector not in MODOS_SELECTOR_VALIDOS:
            raise ValidationError("modo_selector debe ser 'reference', 'one' o 'many'.")
        distancia_rostro = max(0.1, min(1.5, float(entrada.get("distancia_rostro", 0.6))))
        return (
            {
                "video_activo_id": video_id,
                "foto_activo_id": foto_id,
                "consentimiento_id": consentimiento.id,
                "frame_referencia": int(entrada.get("frame_referencia", 0)),
                "posicion_rostro": int(entrada.get("posicion_rostro", 0)),
                "calidad": calidad,
                "modo_selector": modo_selector,
                "distancia_rostro": distancia_rostro,
            },
            [video_id, foto_id],
        )

    def pasos(self) -> Sequence[Any]:
        return self._pasos


class ServicioVistaPreviaFacial:
    def ejecutar(
        self,
        *,
        proyecto_id: str,
        usuario_id: str,
        entrada: dict[str, Any],
    ) -> procesos_api.ProcesoDTO:
        return procesos_api.crear_proceso(
            proyecto_id=proyecto_id,
            usuario_id=usuario_id,
            tipo=JobType.FACE_SWAP_PREVIEW,
            entrada=entrada,
        )
