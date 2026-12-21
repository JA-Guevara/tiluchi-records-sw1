"""Caso de uso y flujo RF-37, RF-39, RF-41, RF-42, RF-44, RF-45: reemplazo facial + marca IA."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any

from tiluchi.activos_multimedia import api as activos_api
from tiluchi.orquestacion_procesos import api as procesos_api
from tiluchi.reemplazo_facial.domain.entidades import (
    MODELOS_REEMPLAZO,
    MODOS_SELECTOR_VALIDOS,
    ParReemplazo,
)
from tiluchi.reemplazo_facial.domain.puertos import (
    ProcesadorVideoFacialPort,
    ReemplazadorRostrosPort,
    RepositorioConsentimientosPort,
)
from tiluchi.shared.domain.enums import JobType, MediaAssetKind
from tiluchi.shared.domain.errores import ForbiddenError, ValidationError
from tiluchi.shared.domain.eventos import EventoDominio
from tiluchi.shared.domain.puertos import BusEventosPort


class PasoReemplazarRostros:
    nombre = "reemplazar_rostros"
    requiere_gpu = True
    duracion_estimada_segundos = 120

    def __init__(
        self,
        *,
        reemplazador: ReemplazadorRostrosPort,
        consentimientos: RepositorioConsentimientosPort,
        bus: BusEventosPort,
    ) -> None:
        self._reemplazador = reemplazador
        self._consentimientos = consentimientos
        self._bus = bus

    def ejecutar(self, contexto: Any) -> None:
        contexto.verificar_cancelado()
        consentimiento_id = str(contexto.entrada["consentimiento_id"])
        consentimiento = self._consentimientos.buscar_por_id(consentimiento_id)
        if consentimiento is None or not consentimiento.esta_vigente:
            raise ForbiddenError(
                "El consentimiento fue revocado antes de ejecutar el reemplazo.",
                code="CONSENT_REVOKED",
            )

        video_id = str(contexto.entrada["video_activo_id"])
        pares = list(contexto.entrada["pares"])
        calidad = str(contexto.entrada.get("calidad", "alta"))
        modelo = MODELOS_REEMPLAZO.get(calidad, "hyperswap_1a_256")
        modo_selector = str(contexto.entrada.get("modo_selector", "reference"))
        distancia_rostro = float(contexto.entrada.get("distancia_rostro", 0.6))

        video_dto, video_actual = activos_api.leer_bytes_activo(video_id)
        nombre_video = video_dto.nombre_archivo
        modelo_final = modelo
        fotos_usadas: list[str] = []

        for idx, par in enumerate(pares):
            contexto.verificar_cancelado()
            foto_id = str(par["foto_activo_id"])
            fotos_usadas.append(foto_id)
            foto_dto, foto_bytes = activos_api.leer_bytes_activo(foto_id)
            pct = int(((idx + 0.2) / max(1, len(pares))) * 95)
            contexto.reportar_progreso(
                pct, f"Reemplazando rostro {idx + 1} de {len(pares)} ({modelo})..."
            )
            try:
                video_actual, modelo_final = self._reemplazador.reemplazar_en_video(
                    nombre_video=nombre_video,
                    video_bytes=video_actual,
                    nombre_foto=foto_dto.nombre_archivo,
                    foto_bytes=foto_bytes,
                    frame_referencia=int(par.get("frame_referencia", 0)),
                    posicion_rostro=int(par.get("posicion_rostro", 0)),
                    modelo=modelo,
                    modo_selector=modo_selector,
                    distancia_rostro=distancia_rostro,
                )
            except ValidationError as exc:
                if exc.code == "CONTENT_POLICY_VIOLATION":
                    self._bus.publicar(
                        EventoDominio(
                            nombre="reemplazo_facial.contenido_rechazado_nsfw",
                            usuario_id=contexto.usuario_id,
                            recurso_tipo="proceso",
                            recurso_id=contexto.proceso_id,
                            datos={"proyecto_id": contexto.proyecto_id},
                        )
                    )
                raise

        temp_dto = activos_api.crear_activo_generado(
            proyecto_id=contexto.proyecto_id,
            usuario_id=contexto.usuario_id,
            tipo=MediaAssetKind.FACE_SWAP_RESULT_VIDEO,
            nombre_archivo=f"{Path(nombre_video).stem}_swap_sin_marca.mp4",
            tipo_mime="video/mp4",
            contenido=video_actual,
            duracion_segundos=video_dto.duracion_segundos,
            metadatos={"temporal_pre_marca": True, "modelo": modelo_final},
        )
        contexto.estado_intermedio.update(
            {
                "video_intermedio_activo_id": temp_dto.id,
                "modelo_usado": modelo_final,
                "fotos_usadas": fotos_usadas,
            }
        )
        contexto.reportar_progreso(100, "Reemplazo facial completado; aplicando marca de agua IA...")


class PasoAplicarMarcaAguaIA:
    nombre = "marcar_contenido_ia"
    requiere_gpu = False
    duracion_estimada_segundos = 25

    def __init__(
        self,
        *,
        procesador_video: ProcesadorVideoFacialPort,
        consentimientos: RepositorioConsentimientosPort,
    ) -> None:
        self._procesador = procesador_video
        self._consentimientos = consentimientos

    def ejecutar(self, contexto: Any) -> None:
        contexto.verificar_cancelado()
        temp_id = str(contexto.estado_intermedio["video_intermedio_activo_id"])
        temp_dto, temp_bytes = activos_api.leer_bytes_activo(temp_id)

        contexto.reportar_progreso(40, "Incrustando marca visible y metadatos 'Generado con IA'...")
        marcado_bytes = self._procesador.aplicar_marca_agua_ia(
            temp_bytes, etiqueta="Generado con IA"
        )
        final_dto = activos_api.crear_activo_generado(
            proyecto_id=contexto.proyecto_id,
            usuario_id=contexto.usuario_id,
            tipo=MediaAssetKind.FACE_SWAP_RESULT_VIDEO,
            nombre_archivo=f"{temp_dto.nombre_archivo.replace('_swap_sin_marca', '')}_ia.mp4",
            tipo_mime="video/mp4",
            contenido=marcado_bytes,
            duracion_segundos=temp_dto.duracion_segundos,
            metadatos={
                "generado_con_ia": True,
                "marca_visible": "Generado con IA",
                "modelo": contexto.estado_intermedio.get("modelo_usado"),
                "consentimiento_id": contexto.entrada["consentimiento_id"],
                "rostros_reemplazados": len(contexto.entrada["pares"]),
                "origen_activo_id": str(contexto.entrada["video_activo_id"]),
            },
        )
        # Eliminar el video intermedio sin marca para que nunca quede accesible (RF-44 + RNF-06)
        activos_api.eliminar_activos_por_ids([temp_id])

        fotos_usadas = list(contexto.estado_intermedio.get("fotos_usadas") or [])
        self._consentimientos.agregar_activos_asociados(
            str(contexto.entrada["consentimiento_id"]), [*fotos_usadas, final_dto.id]
        )
        contexto.resultado.update(
            {
                "resultado_video_activo_id": final_dto.id,
                "modelo": contexto.estado_intermedio.get("modelo_usado"),
                "marca_ia_aplicada": True,
                "rostros_reemplazados": len(contexto.entrada["pares"]),
            }
        )
        contexto.reportar_progreso(100, "Video con reemplazo facial y marca IA listo.")


class FlujoReemplazoFacial:
    tipo = JobType.FACE_SWAP
    requiere_gpu = True

    def __init__(
        self,
        *,
        reemplazador: ReemplazadorRostrosPort,
        procesador_video: ProcesadorVideoFacialPort,
        consentimientos: RepositorioConsentimientosPort,
        bus: BusEventosPort,
    ) -> None:
        self._consentimientos = consentimientos
        self._pasos = [
            PasoReemplazarRostros(
                reemplazador=reemplazador,
                consentimientos=consentimientos,
                bus=bus,
            ),
            PasoAplicarMarcaAguaIA(
                procesador_video=procesador_video,
                consentimientos=consentimientos,
            ),
        ]

    def validar(
        self, proyecto_id: str, usuario_id: str, entrada: dict[str, Any]
    ) -> tuple[dict[str, Any], list[str]]:
        video_id = str(entrada.get("video_activo_id", "")).strip()
        if not video_id:
            raise ValidationError("Se requiere video_activo_id.", code="VIDEO_REQUIRED")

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
                "Debes aceptar un consentimiento vigente antes de ejecutar un reemplazo facial.",
                code="CONSENT_REQUIRED",
            )

        pares_raw = list(entrada.get("pares") or [])
        if not pares_raw and entrada.get("foto_activo_id"):
            pares_raw = [
                {
                    "foto_activo_id": str(entrada["foto_activo_id"]),
                    "frame_referencia": int(entrada.get("frame_referencia", 0)),
                    "posicion_rostro": int(entrada.get("posicion_rostro", 0)),
                }
            ]
        if not pares_raw:
            raise ValidationError(
                "Debes indicar al menos un par rostro-foto para reemplazar.",
                code="FACE_PAIRS_REQUIRED",
            )
        if len(pares_raw) > 5:
            raise ValidationError(
                "Se admiten como máximo 5 reemplazos de rostro en un mismo video.",
                code="TOO_MANY_FACE_PAIRS",
            )

        pares = [
            ParReemplazo(
                foto_activo_id=str(p["foto_activo_id"]),
                frame_referencia=int(p.get("frame_referencia", 0)),
                posicion_rostro=int(p.get("posicion_rostro", 0)),
            )
            for p in pares_raw
        ]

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
        refs = [video_id]
        for par in pares:
            activos_api.obtener_activo_listo(
                par.foto_activo_id,
                proyecto_id=proyecto_id,
                usuario_id=usuario_id,
                tipos_permitidos={
                    MediaAssetKind.FACE_SWAP_SOURCE_IMAGE,
                    MediaAssetKind.PROJECT_COVER_IMAGE,
                },
            )
            refs.append(par.foto_activo_id)

        calidad = str(entrada.get("calidad", "alta"))
        if calidad not in MODELOS_REEMPLAZO:
            raise ValidationError("calidad debe ser 'alta' o 'rapida'.")
        modo_selector = str(entrada.get("modo_selector", "reference"))
        if modo_selector not in MODOS_SELECTOR_VALIDOS:
            raise ValidationError("modo_selector debe ser 'reference', 'one' o 'many'.")
        distancia_rostro = max(0.1, min(1.5, float(entrada.get("distancia_rostro", 0.6))))

        return (
            {
                "video_activo_id": video_id,
                "consentimiento_id": consentimiento.id,
                "pares": [p.a_dict() for p in pares],
                "calidad": calidad,
                "modo_selector": modo_selector,
                "distancia_rostro": distancia_rostro,
            },
            refs,
        )

    def pasos(self) -> Sequence[Any]:
        return self._pasos


class ServicioPlanificarReemplazo:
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
            tipo=JobType.FACE_SWAP,
            entrada=entrada,
        )
