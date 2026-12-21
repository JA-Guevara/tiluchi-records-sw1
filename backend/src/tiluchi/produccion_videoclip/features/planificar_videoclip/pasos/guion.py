"""Casos de uso y flujos RF-46–RF-56: análisis, guion, imágenes, animación y composición."""

from __future__ import annotations

from typing import Any

from tiluchi.orquestacion_procesos import api as procesos_api
from tiluchi.produccion_videoclip.domain.entidades import (
    AnalisisAudio,
    EscenaGuion,
    SeccionAudio,
)
from tiluchi.produccion_videoclip.domain.puertos import (
    GuionistaPort,
)
from tiluchi.shared.domain.enums import (
    EstiloMovimiento,
)


class PasoGenerarGuion:
    nombre = "generar_guion"
    requiere_gpu = True
    duracion_estimada_segundos = 20

    def __init__(self, guionista: GuionistaPort) -> None:
        self._guionista = guionista

    def ejecutar(self, contexto: Any) -> None:
        contexto.verificar_cancelado()
        estilo = str(contexto.entrada.get("estilo_visual", "cinematografico"))
        idea = str(contexto.entrada["prompt_idea"])
        mov = EstiloMovimiento(str(contexto.entrada.get("movimiento_defecto", "zoom")))

        escenas_pre = contexto.entrada.get("escenas_iniciales")
        if escenas_pre:
            escenas = [
                EscenaGuion.desde_dict(e, idx) for idx, e in enumerate(escenas_pre)
            ]
        else:
            raw_an = contexto.estado_intermedio.get("analisis_audio") or {}
            secciones = [
                SeccionAudio(
                    etiqueta=str(s["etiqueta"]),
                    inicio=float(s["inicio"]),
                    fin=float(s["fin"]),
                    energia=float(s.get("energia", 0.5)),
                    es_estribillo=bool(s.get("es_estribillo", False)),
                )
                for s in (raw_an.get("secciones") or [])
            ]
            analisis = AnalisisAudio(
                duracion_segundos=float(raw_an.get("duracion_segundos", 24.0)),
                bpm=float(raw_an.get("bpm", 110.0)),
                energia_promedio=float(raw_an.get("energia_promedio", 0.5)),
                secciones=secciones,
                metodo=str(raw_an.get("metodo", "no_especificado")),
                secciones_estimadas=bool(raw_an.get("secciones_estimadas", True)),
            )
            contexto.reportar_progreso(30, "Generando guion de escenas con IA...")
            escenas = self._guionista.proponer_escenas(
                idea=idea,
                estilo_visual=estilo,
                analisis=analisis,
                movimiento_defecto=mov,
            )

        escenas_dict = [e.a_dict() for e in escenas]
        contexto.estado_intermedio["escenas"] = escenas_dict
        contexto.estado_intermedio["guion_aprobado"] = False
        contexto.reportar_progreso(100, f"Guion listo con {len(escenas)} escena(s).")

        if bool(contexto.entrada.get("pausar_revision_guion", True)):
            procesos_api.pausar_para_revision(
                "Revisa, edita, agrega o quita escenas del guion antes de generar las imágenes.",
                datos_revision={"escenas": escenas_dict, "etapa_revision": "guion"},
            )
