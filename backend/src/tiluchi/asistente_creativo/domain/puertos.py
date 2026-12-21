"""Puertos de dominio de asistente_creativo (DIP + ISP)."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Protocol

from tiluchi.asistente_creativo.domain.entidades import (
    ConversacionAsistente,
    MensajeAsistente,
)


class RepositorioConversacionesPort(Protocol):
    def buscar_por_id(self, conversacion_id: str) -> ConversacionAsistente | None: ...
    def listar_por_proyecto(
        self, usuario_id: str, proyecto_id: str | None
    ) -> list[ConversacionAsistente]: ...
    def guardar_conversacion(self, conv: ConversacionAsistente) -> ConversacionAsistente: ...
    def agregar_mensaje(self, mensaje: MensajeAsistente) -> MensajeAsistente: ...
    def listar_mensajes(self, conversacion_id: str) -> list[MensajeAsistente]: ...
    def eliminar_conversacion(self, conversacion_id: str) -> None: ...
    def eliminar_de_proyecto(self, proyecto_id: str) -> int: ...


class ProveedorLLMPort(Protocol):
    def responder(
        self,
        mensajes: list[dict[str, str]],
        *,
        permitir_ollama: bool = True,
        formato_json: bool = False,
    ) -> tuple[str, str]: ...

    def responder_stream(
        self,
        mensajes: list[dict[str, str]],
        *,
        permitir_ollama: bool = True,
    ) -> tuple[AsyncIterator[str], str]: ...


class ControlFrecuenciaPort(Protocol):
    def verificar_y_registrar(self, usuario_id: str) -> None: ...
