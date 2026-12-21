"""Caso de uso RF-52 + RF-56: regenerar la imagen de una sola escena (o asignar foto propia)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from tiluchi.activos_multimedia import api as activos_api
from tiluchi.orquestacion_procesos import api as procesos_api
from tiluchi.produccion_videoclip.domain.entidades import (
    NEGATIVE_PROMPT_BASE,
    EscenaGuion,
    enriquecer_prompt_con_estilo,
)
from tiluchi.produccion_videoclip.domain.puertos import GeneradorImagenPort
from tiluchi.shared.domain.enums import FormatoVideo, JobStatus, JobType, MediaAssetKind
from tiluchi.shared.domain.errores import ConflictError, NotFoundError, ValidationError


@dataclass(frozen=True)
class ResultadoRegeneracionEscena:
    proceso_id: str
    indice: int
    imagen_activo_id: str
    semilla: int | None
    escena: dict[str, Any]


class ServicioRegenerarEscena:
    def __init__(self, *, generador_imagen: GeneradorImagenPort) -> None:
        self._generador = generador_imagen

    def ejecutar(
        self,
        *,
        proyecto_id: str,
        proceso_id: str,
        indice: int,
        usuario_id: str,
        prompt_visual: str | None = None,
        semilla: int | None = None,
        imagen_propia_activo_id: str | None = None,
    ) -> ResultadoRegeneracionEscena:
        proceso = procesos_api.obtener_proceso(proceso_id, usuario_id=usuario_id)
        if proceso.proyecto_id != proyecto_id or proceso.tipo != JobType.PRODUCE_VIDEOCLIP:
            raise ValidationError("El proceso no corresponde a un videoclip de este proyecto.")
        if proceso.estado != JobStatus.WAITING_USER:
            raise ConflictError(
                "Solo puedes regenerar escenas mientras el proceso espera tu revisión.",
                code="JOB_NOT_WAITING_USER",
            )

        escenas = [
            EscenaGuion.desde_dict(e, idx)
            for idx, e in enumerate(proceso.estado_intermedio.get("escenas") or [])
        ]
        if indice < 0 or indice >= len(escenas):
            raise NotFoundError(f"La escena {indice} no existe en el guion.", code="SCENE_NOT_FOUND")

        escena = escenas[indice]
        if prompt_visual:
            escena.prompt_visual = prompt_visual.strip()

        if imagen_propia_activo_id:
            activos_api.obtener_activo_listo(
                imagen_propia_activo_id,
                proyecto_id=proyecto_id,
                usuario_id=usuario_id,
                tipos_permitidos={
                    MediaAssetKind.PROJECT_COVER_IMAGE,
                    MediaAssetKind.STORYBOARD_SCENE_IMAGE,
                    MediaAssetKind.FACE_SWAP_SOURCE_IMAGE,
                },
            )
            escena.imagen_propia_activo_id = imagen_propia_activo_id
            escena.imagen_generada_activo_id = imagen_propia_activo_id
            nueva_id = imagen_propia_activo_id
            semilla_final = None
        else:
            formato = FormatoVideo(str(proceso.entrada.get("formato", "16:9")))
            ancho, alto = formato.dimensiones
            estilo = str(proceso.entrada.get("estilo_visual", "cinematografico"))
            prompt_final = enriquecer_prompt_con_estilo(escena.prompt_visual, estilo)
            img_bytes, semilla_final = self._generador.generar(
                prompt=prompt_final,
                negative_prompt=NEGATIVE_PROMPT_BASE,
                ancho=ancho,
                alto=alto,
                semilla=semilla,
            )
            dto = activos_api.crear_activo_generado(
                proyecto_id=proyecto_id,
                usuario_id=usuario_id,
                tipo=MediaAssetKind.STORYBOARD_SCENE_IMAGE,
                nombre_archivo=f"escena_{indice + 1:02d}_regen.png",
                tipo_mime="image/png",
                contenido=img_bytes,
                metadatos={
                    "escena_indice": indice,
                    "prompt": prompt_final,
                    "semilla": semilla_final,
                    "regenerada": True,
                },
            )
            escena.imagen_propia_activo_id = None
            escena.imagen_generada_activo_id = dto.id
            escena.semilla = semilla_final
            nueva_id = dto.id

        escenas[indice] = escena
        procesos_api.actualizar_estado_intermedio(
            proceso_id,
            usuario_id,
            {"escenas": [e.a_dict() for e in escenas]},
        )
        return ResultadoRegeneracionEscena(
            proceso_id=proceso.id,
            indice=indice,
            imagen_activo_id=nueva_id,
            semilla=semilla_final,
            escena=escena.a_dict(),
        )
