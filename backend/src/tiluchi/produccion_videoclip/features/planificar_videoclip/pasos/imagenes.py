"""Casos de uso y flujos RF-46–RF-56: análisis, guion, imágenes, animación y composición."""

from __future__ import annotations

from typing import Any

from tiluchi.activos_multimedia import api as activos_api
from tiluchi.orquestacion_procesos import api as procesos_api
from tiluchi.produccion_videoclip.domain.entidades import (
    NEGATIVE_PROMPT_BASE,
    EscenaGuion,
    enriquecer_prompt_con_estilo,
)
from tiluchi.produccion_videoclip.domain.puertos import (
    GeneradorImagenPort,
)
from tiluchi.shared.domain.enums import (
    FormatoVideo,
    MediaAssetKind,
)


class PasoGenerarImagenesEscenas:
    nombre = "generar_imagenes"
    requiere_gpu = True
    duracion_estimada_segundos = 90

    def __init__(self, generador: GeneradorImagenPort) -> None:
        self._generador = generador

    def ejecutar(self, contexto: Any) -> None:
        contexto.verificar_cancelado()
        formato = FormatoVideo(str(contexto.entrada.get("formato", "16:9")))
        ancho, alto = formato.dimensiones
        estilo = str(contexto.entrada.get("estilo_visual", "cinematografico"))
        escenas = [
            EscenaGuion.desde_dict(e, idx)
            for idx, e in enumerate(contexto.estado_intermedio.get("escenas") or [])
        ]

        mapa_generadas: dict[int, str] = {}
        total = max(1, len(escenas))
        for idx, escena in enumerate(escenas):
            contexto.verificar_cancelado()
            if escena.imagen_propia_activo_id:
                escena.imagen_generada_activo_id = escena.imagen_propia_activo_id
                mapa_generadas[idx] = escena.imagen_propia_activo_id
                continue
            if (
                escena.reutilizar_escena_indice is not None
                and escena.reutilizar_escena_indice in mapa_generadas
                and not escena.imagen_generada_activo_id
            ):
                escena.imagen_generada_activo_id = mapa_generadas[escena.reutilizar_escena_indice]
                mapa_generadas[idx] = escena.imagen_generada_activo_id
                continue
            if escena.imagen_generada_activo_id:
                mapa_generadas[idx] = escena.imagen_generada_activo_id
                continue

            pct = int(((idx + 0.1) / total) * 95)
            contexto.reportar_progreso(pct, f"Generando imagen para escena {idx + 1}/{total}...")
            prompt_final = enriquecer_prompt_con_estilo(escena.prompt_visual, estilo)
            img_bytes, semilla = self._generador.generar(
                prompt=prompt_final,
                negative_prompt=NEGATIVE_PROMPT_BASE,
                ancho=ancho,
                alto=alto,
                semilla=escena.semilla,
            )
            dto = activos_api.crear_activo_generado(
                proyecto_id=contexto.proyecto_id,
                usuario_id=contexto.usuario_id,
                tipo=MediaAssetKind.STORYBOARD_SCENE_IMAGE,
                nombre_archivo=f"escena_{idx + 1:02d}.png",
                tipo_mime="image/png",
                contenido=img_bytes,
                metadatos={
                    "escena_indice": idx,
                    "prompt": prompt_final,
                    "semilla": semilla,
                    "formato": formato.value,
                },
            )
            escena.imagen_generada_activo_id = dto.id
            escena.semilla = semilla
            mapa_generadas[idx] = dto.id

        escenas_dict = [e.a_dict() for e in escenas]
        contexto.estado_intermedio["escenas"] = escenas_dict
        contexto.reportar_progreso(100, "Imágenes de todas las escenas generadas.")

        if bool(contexto.entrada.get("pausar_revision_imagenes", True)):
            procesos_api.pausar_para_revision(
                "Revisa las imágenes generadas y regenera solo las que desees antes de animar.",
                datos_revision={"escenas": escenas_dict, "etapa_revision": "imagenes"},
            )
