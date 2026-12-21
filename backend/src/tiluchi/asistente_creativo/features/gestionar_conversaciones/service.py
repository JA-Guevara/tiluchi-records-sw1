"""Caso de uso RF-68: consultar y eliminar historial de conversaciones por proyecto."""

from __future__ import annotations

from tiluchi.asistente_creativo.domain.entidades import ConversacionAsistente
from tiluchi.asistente_creativo.domain.puertos import RepositorioConversacionesPort
from tiluchi.proyectos_estudio import api as proyectos_api
from tiluchi.shared.domain.errores import ForbiddenError, NotFoundError


class ServicioGestionarConversaciones:
    def __init__(self, *, conversaciones: RepositorioConversacionesPort) -> None:
        self._conversaciones = conversaciones

    def listar(
        self, usuario_id: str, proyecto_id: str | None = None
    ) -> list[ConversacionAsistente]:
        if proyecto_id:
            proyectos_api.verificar_propiedad(proyecto_id, usuario_id)
        return self._conversaciones.listar_por_proyecto(usuario_id, proyecto_id)

    def obtener_detalle(
        self, conversacion_id: str, usuario_id: str
    ) -> ConversacionAsistente:
        conv = self._conversaciones.buscar_por_id(conversacion_id)
        if conv is None:
            raise NotFoundError("Conversación no encontrada.", code="CONVERSATION_NOT_FOUND")
        if conv.usuario_id != usuario_id:
            raise ForbiddenError("No tienes permiso sobre esta conversación.", code="CONVERSATION_FORBIDDEN")
        return conv

    def eliminar(self, conversacion_id: str, usuario_id: str) -> None:
        conv = self.obtener_detalle(conversacion_id, usuario_id)
        self._conversaciones.eliminar_conversacion(conv.id)
