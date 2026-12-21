"""Caso de uso RF-65/68 + IA-03/06: chat contextual del asistente con acciones confirmables."""

from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass, field

from tiluchi.activos_multimedia import api as activos_api
from tiluchi.asistente_creativo.domain.entidades import (
    PROMPT_SISTEMA_TILUCHI,
    AccionSugerida,
    ContextoPantalla,
    ConversacionAsistente,
    FiltroStreamingAcciones,
    MensajeAsistente,
    extraer_acciones_de_respuesta,
    normalizar_pantalla,
    sanear_mensaje_usuario,
    sugerir_acciones_contextuales,
    validar_acciones,
)
from tiluchi.asistente_creativo.domain.puertos import (
    ControlFrecuenciaPort,
    ProveedorLLMPort,
    RepositorioConversacionesPort,
)
from tiluchi.orquestacion_procesos import api as procesos_api
from tiluchi.proyectos_estudio import api as proyectos_api
from tiluchi.shared.domain.enums import JobStatus, MediaAssetKind, MediaAssetStatus
from tiluchi.shared.domain.errores import ForbiddenError, NotFoundError
from tiluchi.shared.domain.puertos import RelojPort
from tiluchi.shared.domain.tipos import nuevo_id

# RNF-SEG-03: jamás exponer activos faciales ni consentimientos en el contexto enviado al LLM.
_TIPOS_PRIVADOS_ROSTRO: frozenset[MediaAssetKind] = frozenset(
    {
        MediaAssetKind.FACE_SWAP_SOURCE_IMAGE,
        MediaAssetKind.FACE_SWAP_SOURCE_VIDEO,
        MediaAssetKind.FACE_SWAP_RESULT_VIDEO,
    }
)
_TIPOS_AUDIO_SEPARABLE: frozenset[MediaAssetKind] = frozenset(
    {MediaAssetKind.ORIGINAL_AUDIO, MediaAssetKind.ORIGINAL_VIDEO}
)


@dataclass(frozen=True)
class ContextoValidado:
    pantalla: str | None
    proyecto_id: str | None
    mensaje_limpio: str
    audios_validos: set[str]
    primer_audio: tuple[str, str] | None
    procesos_reintentables: set[str]
    procesos_guion_editables: set[str]
    proceso_fallido: tuple[str, str] | None
    proceso_revision: tuple[str, str, str] | None


@dataclass(frozen=True)
class ResultadoMensajeAsistente:
    conversacion_id: str
    mensaje_respuesta: MensajeAsistente
    proveedor: str
    gpu_ocupada: bool
    acciones: list[AccionSugerida] = field(default_factory=list)


class ServicioConversarAsistente:
    def __init__(
        self,
        *,
        conversaciones: RepositorioConversacionesPort,
        llm: ProveedorLLMPort,
        reloj: RelojPort,
        frecuencia: ControlFrecuenciaPort | None = None,
    ) -> None:
        self._conversaciones = conversaciones
        self._llm = llm
        self._reloj = reloj
        self._frecuencia = frecuencia

    def _preparar_contexto(
        self,
        *,
        usuario_id: str,
        mensaje_texto: str,
        proyecto_id: str | None = None,
        conversacion_id: str | None = None,
        contexto: ContextoPantalla | None = None,
    ) -> tuple[ConversacionAsistente, list[dict[str, str]], bool, ContextoValidado]:
        if self._frecuencia is not None:
            self._frecuencia.verificar_y_registrar(usuario_id)

        limpio = sanear_mensaje_usuario(mensaje_texto)
        pantalla = normalizar_pantalla(contexto.pantalla if contexto else None)
        proy_efectivo = proyecto_id or (contexto.proyecto_id if contexto else None)
        proceso_foco_id = contexto.proceso_id if contexto else None

        bloques: list[str] = []
        if pantalla:
            bloques.append(f"Pantalla actual del usuario: {pantalla}.")

        audios_validos: set[str] = set()
        primer_audio: tuple[str, str] | None = None
        if proy_efectivo:
            proy = proyectos_api.verificar_propiedad(proy_efectivo, usuario_id)
            bloques.append(
                f"Proyecto actual: '{proy.titulo}' (id={proy.id}). "
                f"Descripción: {proy.descripcion or 'Sin descripción'}."
            )
            activos = [
                a
                for a in activos_api.listar_activos_proyecto(proy.id)
                if a.estado == MediaAssetStatus.READY and a.tipo not in _TIPOS_PRIVADOS_ROSTRO
            ]
            if activos:
                resumen_activos: list[str] = []
                for a in activos[:8]:
                    dur = f", {a.duracion_segundos:.0f}s" if a.duracion_segundos else ""
                    resumen_activos.append(f"- {a.nombre_archivo} ({a.tipo.value}{dur}, id={a.id})")
                    if a.tipo in _TIPOS_AUDIO_SEPARABLE:
                        audios_validos.add(a.id)
                        if primer_audio is None:
                            primer_audio = (a.id, a.nombre_archivo)
                bloques.append("Archivos del proyecto:\n" + "\n".join(resumen_activos))

        recientes = procesos_api.listar_recientes_usuario(usuario_id, limite=6)
        if proy_efectivo:
            recientes = [p for p in recientes if p.proyecto_id == proy_efectivo]

        procesos_reintentables: set[str] = set()
        procesos_guion_editables: set[str] = set()
        proceso_fallido: tuple[str, str] | None = None
        proceso_revision: tuple[str, str, str] | None = None

        if proceso_foco_id:
            try:
                foco = procesos_api.obtener_proceso(proceso_foco_id, usuario_id=usuario_id)
                if all(p.id != foco.id for p in recientes):
                    recientes.insert(0, foco)
            except (NotFoundError, ForbiddenError):
                pass

        if recientes:
            lineas_proc: list[str] = []
            for p in recientes[:5]:
                err = f" · error: {p.mensaje_error[:140]}" if p.mensaje_error else ""
                lineas_proc.append(
                    f"- {p.tipo.value} [{p.estado.value}, {p.progreso}%] (id={p.id}{err})"
                )
                if p.estado in (JobStatus.FAILED, JobStatus.CANCELLED):
                    procesos_reintentables.add(p.id)
                    if proceso_fallido is None:
                        proceso_fallido = (p.id, p.tipo.value)
                if p.estado == JobStatus.WAITING_USER:
                    if proceso_revision is None:
                        proceso_revision = (p.id, p.proyecto_id, p.tipo.value)
                    if p.tipo.value in {"GENERATE_STORYBOARD", "PRODUCE_VIDEOCLIP"}:
                        procesos_guion_editables.add(p.id)
            bloques.append("Procesos recientes:\n" + "\n".join(lineas_proc))

        cola = procesos_api.resumen_cola()
        bloques.append(
            f"Estado del estudio: IA local {'disponible' if cola.ia_local_disponible else 'apagada'}, "
            f"GPU {'ocupada' if cola.gpu_ocupada else 'libre'}, procesos en cola: {cola.pendientes}."
        )
        texto_contexto = ("\n\nContexto verificado del usuario:\n" + "\n".join(bloques))[:1400]

        ahora = self._reloj.ahora()
        if conversacion_id:
            conv = self._conversaciones.buscar_por_id(conversacion_id)
            if conv is None:
                raise NotFoundError("Conversación no encontrada.", code="CONVERSATION_NOT_FOUND")
            if conv.usuario_id != usuario_id:
                raise ForbiddenError(
                    "No tienes permiso sobre esta conversación.", code="CONVERSATION_FORBIDDEN"
                )
        else:
            conv = self._conversaciones.guardar_conversacion(
                ConversacionAsistente(
                    id=nuevo_id(),
                    proyecto_id=proy_efectivo,
                    usuario_id=usuario_id,
                    titulo=limpio[:80],
                    creado_en=ahora,
                    actualizado_en=ahora,
                )
            )

        self._conversaciones.agregar_mensaje(
            MensajeAsistente(
                id=nuevo_id(),
                conversacion_id=conv.id,
                rol="user",
                contenido=limpio,
                proveedor=None,
                creado_en=ahora,
            )
        )
        historial = self._conversaciones.listar_mensajes(conv.id)[-12:]
        mensajes_llm = [
            {"role": "system", "content": PROMPT_SISTEMA_TILUCHI + texto_contexto},
            *[{"role": m.rol, "content": m.contenido} for m in historial],
        ]
        validado = ContextoValidado(
            pantalla=pantalla,
            proyecto_id=proy_efectivo,
            mensaje_limpio=limpio,
            audios_validos=audios_validos,
            primer_audio=primer_audio,
            procesos_reintentables=procesos_reintentables,
            procesos_guion_editables=procesos_guion_editables,
            proceso_fallido=proceso_fallido,
            proceso_revision=proceso_revision,
        )
        return conv, mensajes_llm, cola.gpu_ocupada, validado

    @staticmethod
    def _resolver_respuesta_y_acciones(
        contenido_bruto: str, validado: ContextoValidado
    ) -> tuple[str, list[AccionSugerida]]:
        limpio, propuestas = extraer_acciones_de_respuesta(contenido_bruto)
        acciones = validar_acciones(
            propuestas,
            proyecto_id=validado.proyecto_id,
            audios_validos=validado.audios_validos,
            procesos_reintentables=validado.procesos_reintentables,
            procesos_guion_editables=validado.procesos_guion_editables,
        )
        if not acciones:
            acciones = sugerir_acciones_contextuales(
                validado.mensaje_limpio,
                pantalla=validado.pantalla,
                proyecto_id=validado.proyecto_id,
                primer_audio=validado.primer_audio,
                proceso_fallido=validado.proceso_fallido,
                proceso_revision=validado.proceso_revision,
            )
        return limpio, acciones

    def conversar(
        self,
        *,
        usuario_id: str,
        mensaje: str,
        proyecto_id: str | None = None,
        conversacion_id: str | None = None,
        contexto: ContextoPantalla | None = None,
    ) -> ResultadoMensajeAsistente:
        conv, mensajes_llm, gpu_ocupada, validado = self._preparar_contexto(
            usuario_id=usuario_id,
            mensaje_texto=mensaje,
            proyecto_id=proyecto_id,
            conversacion_id=conversacion_id,
            contexto=contexto,
        )
        respuesta_bruta, proveedor = self._llm.responder(
            mensajes_llm, permitir_ollama=not gpu_ocupada
        )
        respuesta_txt, acciones = self._resolver_respuesta_y_acciones(respuesta_bruta, validado)
        ahora = self._reloj.ahora()
        msg_resp = self._conversaciones.agregar_mensaje(
            MensajeAsistente(
                id=nuevo_id(),
                conversacion_id=conv.id,
                rol="assistant",
                contenido=respuesta_txt,
                proveedor=proveedor,
                creado_en=ahora,
            )
        )
        conv.actualizado_en = ahora
        self._conversaciones.guardar_conversacion(conv)
        return ResultadoMensajeAsistente(
            conversacion_id=conv.id,
            mensaje_respuesta=msg_resp,
            proveedor=proveedor,
            gpu_ocupada=gpu_ocupada,
            acciones=acciones,
        )

    @staticmethod
    def crear_filtro_stream() -> FiltroStreamingAcciones:
        return FiltroStreamingAcciones()

    def preparar_stream(
        self,
        *,
        usuario_id: str,
        mensaje: str,
        proyecto_id: str | None = None,
        conversacion_id: str | None = None,
        contexto: ContextoPantalla | None = None,
    ) -> tuple[ConversacionAsistente, AsyncIterator[str], str, bool, ContextoValidado]:
        from tiluchi.shared.domain.errores import DomainError

        conv, mensajes_llm, gpu_ocupada, validado = self._preparar_contexto(
            usuario_id=usuario_id,
            mensaje_texto=mensaje,
            proyecto_id=proyecto_id,
            conversacion_id=conversacion_id,
            contexto=contexto,
        )
        iterador_bruto, proveedor = self._llm.responder_stream(
            mensajes_llm, permitir_ollama=not gpu_ocupada
        )
        estado_stream = {"proveedor": proveedor, "gpu_ocupada": gpu_ocupada}

        async def flujo_seguro() -> AsyncIterator[str]:
            emitido = False
            try:
                async for fragmento in iterador_bruto:
                    if fragmento:
                        emitido = True
                        yield fragmento
            except DomainError:
                if not emitido:
                    texto_fb, prov_fb = self._llm.responder(mensajes_llm, permitir_ollama=False)
                    estado_stream["proveedor"] = prov_fb
                    if texto_fb:
                        emitido = True
                        yield texto_fb
            if not emitido:
                texto_fb, prov_fb = self._llm.responder(mensajes_llm, permitir_ollama=False)
                estado_stream["proveedor"] = prov_fb
                if texto_fb:
                    yield texto_fb

        return conv, flujo_seguro(), proveedor, gpu_ocupada, validado, estado_stream  # type: ignore[return-value]

    def registrar_respuesta_stream(
        self,
        conv: ConversacionAsistente,
        contenido_completo: str,
        proveedor: str,
        validado: ContextoValidado | None = None,
    ) -> tuple[MensajeAsistente, list[AccionSugerida]]:
        if validado is not None:
            limpio, acciones = self._resolver_respuesta_y_acciones(contenido_completo, validado)
        else:
            limpio, acciones = contenido_completo.strip(), []
        ahora = self._reloj.ahora()
        msg = self._conversaciones.agregar_mensaje(
            MensajeAsistente(
                id=nuevo_id(),
                conversacion_id=conv.id,
                rol="assistant",
                contenido=limpio,
                proveedor=proveedor,
                creado_en=ahora,
            )
        )
        conv.actualizado_en = ahora
        self._conversaciones.guardar_conversacion(conv)
        return msg, acciones
