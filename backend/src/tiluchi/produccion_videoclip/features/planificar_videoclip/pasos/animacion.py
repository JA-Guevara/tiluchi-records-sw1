"""Casos de uso y flujos RF-46–RF-56: análisis, guion, imágenes, animación y composición."""

from __future__ import annotations

from typing import Any

from tiluchi.activos_multimedia import api as activos_api
from tiluchi.produccion_videoclip.domain.entidades import (
    EscenaGuion,
)
from tiluchi.produccion_videoclip.domain.puertos import (
    AnimadorEscenaPort,
    CompositorVideoclipPort,
)
from tiluchi.shared.domain.enums import (
    EstiloMovimiento,
    FormatoVideo,
    MediaAssetKind,
)
from tiluchi.shared.domain.errores import ServiceUnavailableError, ValidationError


class PasoAnimarEscenas:
    nombre = "animar_escenas"
    requiere_gpu = True
    duracion_estimada_segundos = 90

    def __init__(
        self,
        *,
        animador_svd: AnimadorEscenaPort,
        compositor: CompositorVideoclipPort,
        svd_habilitado: bool = True,
    ) -> None:
        self._animador_svd = animador_svd
        self._compositor = compositor
        # IA_SVD_HABILITADO: SVD es opcional (pesado para 4 GB); sin él se usa zoom con FFmpeg.
        self._svd_habilitado = svd_habilitado

    def ejecutar(self, contexto: Any) -> None:
        contexto.verificar_cancelado()
        formato = FormatoVideo(str(contexto.entrada.get("formato", "16:9")))
        ancho, alto = formato.dimensiones
        escenas = [
            EscenaGuion.desde_dict(e, idx)
            for idx, e in enumerate(contexto.estado_intermedio.get("escenas") or [])
        ]
        total = max(1, len(escenas))
        for idx, escena in enumerate(escenas):
            contexto.verificar_cancelado()
            img_id = escena.imagen_propia_activo_id or escena.imagen_generada_activo_id
            if not img_id:
                raise ValidationError(
                    f"La escena {idx + 1} no tiene imagen asignada.", code="SCENE_IMAGE_MISSING"
                )
            img_dto, img_bytes = activos_api.leer_bytes_activo(img_id)
            pct = int(((idx + 0.1) / total) * 95)
            contexto.reportar_progreso(
                pct,
                f"Animando escena {idx + 1}/{total} ({escena.movimiento.value})...",
            )
            clip_bytes: bytes | None = None
            if escena.movimiento == EstiloMovimiento.SVD and self._svd_habilitado:
                try:
                    clip_bytes = self._animador_svd.animar_con_svd(
                        nombre_imagen=img_dto.nombre_archivo,
                        imagen_bytes=img_bytes,
                        ancho=ancho,
                        alto=alto,
                        semilla=escena.semilla,
                    )
                except ServiceUnavailableError:
                    contexto.reportar_progreso(
                        pct, f"SVD no está instalado; la escena {idx + 1} usará zoom."
                    )
            if clip_bytes is None:
                movimiento = (
                    EstiloMovimiento.ZOOM
                    if escena.movimiento == EstiloMovimiento.SVD
                    else escena.movimiento
                )
                clip_bytes = self._compositor.animar_imagen_estatica(
                    imagen_bytes=img_bytes,
                    duracion_segundos=escena.duracion,
                    movimiento=movimiento,
                    ancho=ancho,
                    alto=alto,
                )
            clip_dto = activos_api.crear_activo_generado(
                proyecto_id=contexto.proyecto_id,
                usuario_id=contexto.usuario_id,
                tipo=MediaAssetKind.VIDEO_CLIP,
                nombre_archivo=f"clip_escena_{idx + 1:02d}.mp4",
                tipo_mime="video/mp4",
                contenido=clip_bytes,
                duracion_segundos=escena.duracion,
                metadatos={"escena_indice": idx, "movimiento": escena.movimiento.value},
            )
            escena.clip_activo_id = clip_dto.id

        contexto.estado_intermedio["escenas"] = [e.a_dict() for e in escenas]
        contexto.reportar_progreso(100, "Clips animados generados.")
