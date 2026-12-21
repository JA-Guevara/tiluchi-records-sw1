"""Caso de uso RF-51 + RF-54 + RF-56: editar/agregar/quitar escenas del guion y aprobar."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from tiluchi.activos_multimedia import api as activos_api
from tiluchi.orquestacion_procesos import api as procesos_api
from tiluchi.produccion_videoclip.domain.entidades import EscenaGuion, GuionVideoclip
from tiluchi.shared.domain.enums import FormatoVideo, JobStatus, JobType, MediaAssetKind
from tiluchi.shared.domain.errores import ConflictError, ValidationError


@dataclass(frozen=True)
class ResultadoRevisionGuion:
    proceso_id: str
    estado: str
    escenas: list[dict[str, Any]]


class ServicioRevisarGuion:
    def ejecutar(
        self,
        *,
        proyecto_id: str,
        proceso_id: str,
        usuario_id: str,
        escenas_raw: list[dict[str, Any]],
        aprobar_y_continuar: bool = True,
    ) -> ResultadoRevisionGuion:
        proceso = procesos_api.obtener_proceso(proceso_id, usuario_id=usuario_id)
        if proceso.proyecto_id != proyecto_id or proceso.tipo != JobType.PRODUCE_VIDEOCLIP:
            raise ValidationError(
                "El proceso indicado no corresponde a un videoclip de este proyecto.",
                code="INVALID_VIDEOCLIP_JOB",
            )
        if proceso.estado != JobStatus.WAITING_USER:
            raise ConflictError(
                "Solo puedes modificar el guion cuando el proceso espera tu revisión.",
                code="JOB_NOT_WAITING_USER",
            )

        escenas = [EscenaGuion.desde_dict(e, idx) for idx, e in enumerate(escenas_raw)]
        guion = GuionVideoclip(
            idea=str(proceso.entrada.get("prompt_idea", "")),
            estilo_visual=str(proceso.entrada.get("estilo_visual", "cinematografico")),
            formato=FormatoVideo(str(proceso.entrada.get("formato", "16:9"))),
            escenas=escenas,
        )
        guion.validar_y_normalizar()

        for escena in guion.escenas:
            if escena.imagen_propia_activo_id:
                activos_api.obtener_activo_listo(
                    escena.imagen_propia_activo_id,
                    proyecto_id=proyecto_id,
                    usuario_id=usuario_id,
                    tipos_permitidos={
                        MediaAssetKind.PROJECT_COVER_IMAGE,
                        MediaAssetKind.STORYBOARD_SCENE_IMAGE,
                        MediaAssetKind.FACE_SWAP_SOURCE_IMAGE,
                    },
                )

        datos = {
            "escenas": [e.a_dict() for e in guion.escenas],
            "guion_aprobado": aprobar_y_continuar,
        }
        if aprobar_y_continuar:
            actualizado = procesos_api.reanudar_proceso_esperando(
                proceso_id, usuario_id, datos
            )
        else:
            actualizado = procesos_api.actualizar_estado_intermedio(
                proceso_id, usuario_id, datos
            )
        return ResultadoRevisionGuion(
            proceso_id=actualizado.id,
            estado=actualizado.estado.value,
            escenas=datos["escenas"],
        )
